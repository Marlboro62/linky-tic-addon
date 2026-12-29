"""Calcul des jours, heures et demi-heures à partir des relevés bruts (sans base ni Home Assistant).

Le service charge les relevés depuis PostgreSQL, appelle `calculer` sur une période, puis enregistre
le résultat. Le même code sert à l'import de l'historique et au temps réel.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta

from .decoupage import (
    DEMI_HEURE,
    HEURE,
    JourIndex,
    Releve,
    agreger_jours,
    bornes_jour,
    couleur_depuis_conso,
    deltas,
    heure_en_cours,
    jour_local,
    pmax_du_jour,
    points_ccasn,
    prolonger,
)
from .prix import Grille
from .tarifs import COULEURS, TARIFS, est_heure_creuse_tempo, jour_tempo


# En dessous (kWh par demi-heure, soit 2 W de moyenne), l'index qui monte n'est pas significatif
SEUIL_KWH_DEMI_HEURE = 0.001
KWH_CCASN_NULLE = 0.02  # au-delà, une demi-heure à 0 W contredit les index


@dataclass
class Jour:
    date: date
    total: float | None = None
    hc: float | None = None
    hp: float | None = None
    # kWh par (couleur, tarif) : {"BLEU": {"HC": 3.2, "HP": 8.1}, …}
    detail: dict[str, dict[str, float]] = field(default_factory=dict)
    cout: float | None = None
    cout_hc: float | None = None
    cout_hp: float | None = None
    couleur: str | None = None  # couleur du jour Tempo qui commence à 6 h ce jour-là
    source_couleur: str | None = None
    pmax_va: float | None = None
    pmax_heure: datetime | None = None
    complet: bool = False


@dataclass
class DemiHeure:
    debut: datetime
    kwh: float | None  # d'après les index
    w_ccasn: float | None  # courbe de charge du Linky
    tarif: str
    couleur: str | None
    cout: float | None


@dataclass
class Horaire:
    """Consommation et coût d'une heure, par couleur et tarif (statistiques du tableau de bord Énergie)."""

    debut: datetime
    kwh: dict[tuple[str, str], float]
    cout: dict[tuple[str, str], float | None]


@dataclass
class Donnees:
    index: Mapping[str, list[Releve]]  # relevés nettoyés par index (easf01 …)
    correspondance: Mapping[str, tuple[str, str]]
    grille: Grille
    couleurs: Mapping[date, tuple[str, str]] = field(default_factory=dict)  # jour Tempo → (couleur, source)
    smaxsn: list[Releve] = field(default_factory=list)
    smaxsn_veille: list[Releve] = field(default_factory=list)
    ccasn: list[Releve] = field(default_factory=list)
    puissance_souscrite_kva: float | None = None
    tempo: bool = True  # hors Tempo (Base, HC/HP) : aucune couleur de jour


@dataclass
class Resultat:
    jours: dict[date, Jour]
    horaires: list[Horaire]
    demi_heures: list[DemiHeure]
    couleurs: dict[date, tuple[str, str]]


def calculer(d: Donnees, premier: date, dernier: date) -> Resultat:
    """Jours de `premier` à `dernier` inclus (heure de Paris)."""
    debut, _ = bornes_jour(premier - timedelta(days=1))  # la veille : couleur du jour Tempo de 0 h à 6 h
    _, fin = bornes_jour(dernier + timedelta(days=1))
    cles = [c for c in d.correspondance if c in d.index]
    index = prolonger({c: d.index[c] for c in cles})

    horaires = {c: deltas(index[c], debut, fin, HEURE) for c in cles}
    demis = {c: deltas(index[c], debut, fin, DEMI_HEURE) for c in cles}

    # Couleurs : STGE / LTARF / import d'abord, sinon déduites de l'index qui a monté
    couleurs: dict[date, tuple[str, str]] = {}
    j = premier - timedelta(days=1)
    while j <= dernier:
        if not d.tempo:
            pass
        elif j in d.couleurs:
            couleurs[j] = d.couleurs[j]
        else:
            c = couleur_depuis_conso(horaires, d.correspondance, j)
            if c:
                couleurs[j] = (c, "index")
        j += timedelta(days=1)

    jours_index = agreger_jours(horaires)

    # Heures : kWh et coût par (couleur, tarif)
    heures: dict[datetime, Horaire] = {}
    for cle in cles:
        couleur, tarif = d.correspondance[cle]
        for h, kwh in horaires[cle].items():
            hr = heures.setdefault(h, Horaire(h, {}, {}))
            hr.kwh[(couleur, tarif)] = hr.kwh.get((couleur, tarif), 0.0) + kwh
            p = d.grille.prix(jour_local(h), couleur, tarif)
            if p is None and kwh > 0:
                hr.cout[(couleur, tarif)] = None
            elif hr.cout.get((couleur, tarif), 0.0) is not None:
                hr.cout[(couleur, tarif)] = hr.cout.get((couleur, tarif), 0.0) + kwh * (p or 0.0)

    heures_par_jour: dict[date, list[Horaire]] = {}
    for h in heures.values():
        heures_par_jour.setdefault(jour_local(h.debut), []).append(h)

    # Heure entamée : comptée dans la journée en cours seulement. La table des heures et les statistiques Énergie ne
    # reçoivent que des heures entières, et la journée reste incomplète.
    for cle in cles:
        partie = heure_en_cours(index[cle], fin)
        if partie is None:
            continue
        h, kwh = partie
        j, (couleur, tarif) = jour_local(h), d.correspondance[cle]
        ji = jours_index.setdefault(j, JourIndex(j))
        ji.par_index[cle] = ji.par_index.get(cle, 0.0) + kwh
        if kwh > 0:
            p = d.grille.prix(j, couleur, tarif)
            heures_par_jour.setdefault(j, []).append(Horaire(h, {(couleur, tarif): kwh}, {(couleur, tarif): None if p is None else kwh * p}))

    jours: dict[date, Jour] = {}
    j = premier
    while j <= dernier:
        jr = Jour(j)
        ji = jours_index.get(j)
        if ji is not None:
            detail: dict[str, dict[str, float]] = {}
            for cle, kwh in ji.par_index.items():
                couleur, tarif = d.correspondance[cle]
                detail.setdefault(couleur, {}).setdefault(tarif, 0.0)
                detail[couleur][tarif] += kwh
            jr.detail = {c: {t: round(v, 3) for t, v in tv.items()} for c, tv in detail.items()}
            jr.hc = round(sum(tv.get("HC", 0.0) for tv in detail.values()), 3)
            jr.hp = round(sum(tv.get("HP", 0.0) for tv in detail.values()), 3)
            jr.total = round(jr.hc + jr.hp, 3)
            jr.complet = ji.complet
            # Coûts : somme des heures du jour
            c_hc = c_hp = 0.0
            connu = True
            for hr in heures_par_jour.get(j, []):
                for (_couleur, tarif), cout in hr.cout.items():
                    if cout is None:
                        connu = False
                    elif tarif == "HC":
                        c_hc += cout
                    else:
                        c_hp += cout
            if connu:
                jr.cout_hc, jr.cout_hp = round(c_hc, 4), round(c_hp, 4)
                jr.cout = round(c_hc + c_hp, 4)
        if j in couleurs:
            jr.couleur, jr.source_couleur = couleurs[j]
        pm = pmax_du_jour(d.smaxsn, j, d.smaxsn_veille)
        if pm:
            jr.pmax_va, jr.pmax_heure = pm
        jours[j] = jr
        j += timedelta(days=1)

    # Demi-heures
    ccasn = points_ccasn(d.ccasn)
    d0, _ = bornes_jour(premier)
    _, d1 = bornes_jour(dernier)
    demi_heures: list[DemiHeure] = []
    t = d0
    while t < d1:
        kwh = None
        cout: float | None = 0.0
        par_periode: dict[tuple[str, str], float] = {}
        for cle in cles:
            v = demis[cle].get(t)
            if v is None:
                continue
            kwh = (kwh or 0.0) + v
            couleur, tarif = d.correspondance[cle]
            par_periode[(couleur, tarif)] = par_periode.get((couleur, tarif), 0.0) + v
            p = d.grille.prix(jour_local(t), couleur, tarif)
            if p is None:
                if v > 0:
                    cout = None
            elif cout is not None:
                cout += v * p
        # Tarif et couleur de la demi-heure : ceux de l'index qui a réellement monté. Le compteur applique ainsi
        # ses propres plages (saisonnières ou non) ; les horaires Tempo ne servent que sans consommation mesurée.
        principale = max(par_periode, key=par_periode.get) if par_periode else None
        if principale and par_periode[principale] > SEUIL_KWH_DEMI_HEURE:
            couleur, tarif = principale
        else:
            tarif = "HC" if est_heure_creuse_tempo(t) else "HP"
            couleur = couleurs.get(jour_tempo(t), (None, None))[0]
        w = ccasn.get(t)
        if w == 0 and kwh is not None and kwh > KWH_CCASN_NULLE:
            w = None  # l'index a monté : ce 0 n'est pas une mesure (ZLinky redémarré, mode historique)
        if kwh is None:
            cout = None
            if w is not None and couleur:
                p = d.grille.prix(jour_local(t), couleur, tarif)
                cout = w / 1000 * 0.5 * p if p is not None else None
        if kwh is not None or w is not None:
            demi_heures.append(
                DemiHeure(t, round(kwh, 6) if kwh is not None else None, w, tarif, couleur,
                          round(cout, 6) if cout is not None else None)
            )
        t += DEMI_HEURE

    d0p, _ = bornes_jour(premier)
    liste_heures = sorted((h for h in heures.values() if d0p <= h.debut < d1), key=lambda h: h.debut)
    return Resultat(jours, liste_heures, demi_heures, couleurs)


def cles_stat() -> list[tuple[str, str]]:
    return [(c, t) for c in COULEURS for t in TARIFS]
