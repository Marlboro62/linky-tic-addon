"""Import de l'historique « Télécharger mes données » de l'espace client EDF (archive mes-donnees-elec-….zip).

Fichiers utilisés (texte ISO-8859-1, séparateur « ; », en-têtes de quelques lignes) :
- mes-puissances-atteintes-30min-….csv : courbe de charge Enedis. Une ligne « JJ/MM/AAAA;; » ouvre chaque jour,
  puis « HH:MM:SS;W;Nature », du plus récent au plus ancien ; l'heure est la FIN de la demi-heure, « 00:00:00 »
  étant la fin du jour (minuit suivant). Les relevés hors demi-heure (« 10:43:02 ») sont ignorés.
- mes-index-elec-….csv : « JJ/MM/AAAA;Type;HC Bleu;HP Bleu;HC Blanc;HP Blanc;HC Rouge;HP Rouge » en kWh entiers,
  index à 0 h ce jour-là. Sert à la couleur Tempo de chaque jour : l'index HP qui a monté pendant la journée.
- ma-puissance-max-….csv : « JJ/MM/AAAA;VA », puissance max du jour (sans l'heure).
- ma-conso-quotidienne-….csv : « JJ/MM/AAAA;kWh;Nature », arrondi au kWh : contrôle seulement.

Les index EDF étant arrondis au kWh, les index par demi-heure sont reconstruits à partir de la courbe : chaque
demi-heure va à l'index de sa couleur (jour Tempo de 6 h à 6 h) et de son tarif (heures creuses Tempo de 22 h à 6 h, ou
celles du contrat HC/HP : `heures_creuses_datees`).
Les valeurs sont raccordées au premier relevé réel de chaque index (ZLinky) : elles en sont la continuation vers le
passé, sans saut à la jonction. Rien n'est créé à partir de ce premier relevé.
"""

from __future__ import annotations

import io
import re
import zipfile
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, time, timedelta

from .comparatif import dans_plages, lire_plages
from .decoupage import DEMI_HEURE, Releve, bornes_jour, points_ccasn as courbe_compteur
from .tarifs import COULEURS, PARIS, est_heure_creuse_tempo, jour_tempo

# Colonnes du fichier d'index, dans l'ordre
COLONNES_INDEX = (("BLEU", "HC"), ("BLEU", "HP"), ("BLANC", "HC"), ("BLANC", "HP"), ("ROUGE", "HC"), ("ROUGE", "HP"))
_DATE = re.compile(r"^(\d{2})/(\d{2})/(\d{4})$")
_HEURE = re.compile(r"^(\d{2}):(\d{2}):(\d{2})$")


@dataclass
class DonneesEdf:
    courbe: dict[datetime, float] = field(default_factory=dict)  # début de demi-heure (UTC) → W moyens
    index: dict[date, tuple[int, ...]] = field(default_factory=dict)  # jour → 6 index (kWh) à 0 h
    pmax: dict[date, float] = field(default_factory=dict)  # jour → VA
    quotidien: dict[date, float] = field(default_factory=dict)  # jour → kWh (contrôle)
    fichiers: list[str] = field(default_factory=list)


def _texte(contenu: bytes) -> str:
    for enc in ("utf-8-sig", "iso-8859-1"):
        try:
            return contenu.decode(enc)
        except UnicodeDecodeError:
            continue
    return contenu.decode("iso-8859-1", errors="replace")


def _jour(s: str) -> date | None:
    m = _DATE.match(s.strip())
    return date(int(m.group(3)), int(m.group(2)), int(m.group(1))) if m else None


def _nombre(s: str) -> float | None:
    s = s.strip().replace(" ", "").replace("\xa0", "").replace(" ", "").replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def lire_courbe(texte: str) -> dict[datetime, float]:
    """Début de chaque demi-heure (UTC) → puissance moyenne (W)."""
    out: dict[datetime, float] = {}
    jour: date | None = None
    vus: dict[datetime, int] = {}  # heure locale de fin → nombre de fois vue dans ce jour (changement d'heure d'hiver)
    for ligne in texte.splitlines():
        c = ligne.split(";")
        j = _jour(c[0])
        if j:
            jour, vus = j, {}
            continue
        m = _HEURE.match(c[0].strip())
        if not (m and jour and len(c) > 1) or m.group(2) not in ("00", "30") or m.group(3) != "00":
            continue
        w = _nombre(c[1])
        if w is None:
            continue
        h, mi = int(m.group(1)), int(m.group(2))
        fin_locale = datetime.combine(jour + timedelta(days=1), time(0)) if (h, mi) == (0, 0) else datetime.combine(jour, time(h, mi))
        # Heure d'hiver : la même heure locale apparaît deux fois ; le fichier va du plus récent au plus ancien,
        # la première occurrence est donc la seconde dans le temps (fold=1)
        n = vus.get(fin_locale, 0)
        vus[fin_locale] = n + 1
        fin = fin_locale.replace(tzinfo=PARIS, fold=1 if n == 0 else 0)
        if n == 0 and fin.utcoffset() == fin_locale.replace(tzinfo=PARIS, fold=0).utcoffset():
            fin = fin_locale.replace(tzinfo=PARIS)  # heure non ambiguë
        debut = fin.astimezone(UTC) - DEMI_HEURE
        out.setdefault(debut, w)
    return out


def lire_index(texte: str) -> dict[date, tuple[int, ...]]:
    out = {}
    for ligne in texte.splitlines():
        c = ligne.split(";")
        j = _jour(c[0])
        if not j or len(c) < 8:
            continue
        valeurs = [_nombre(x) for x in c[2:8]]
        if all(v is not None for v in valeurs):
            out[j] = tuple(int(v) for v in valeurs)
    return out


def lire_jour_valeur(texte: str) -> dict[date, float]:
    out = {}
    for ligne in texte.splitlines():
        c = ligne.split(";")
        j = _jour(c[0])
        if j and len(c) > 1 and (v := _nombre(c[1])) is not None:
            out[j] = v
    return out


def lire(fichiers: Mapping[str, bytes]) -> DonneesEdf:
    """Fichiers déposés : l'archive .zip telle quelle et/ou les CSV, par nom."""
    contenus: dict[str, bytes] = {}
    for nom, donnees in fichiers.items():
        if nom.lower().endswith(".zip"):
            with zipfile.ZipFile(io.BytesIO(donnees)) as z:
                for n in z.namelist():
                    if n.lower().endswith(".csv"):
                        contenus[n.rsplit("/", 1)[-1]] = z.read(n)
        elif nom.lower().endswith(".csv"):
            contenus[nom] = donnees
    d = DonneesEdf()
    for nom, contenu in contenus.items():
        n = nom.lower()
        t = _texte(contenu)
        if "puissances-atteintes-30min" in n:
            d.courbe.update(lire_courbe(t))
        elif "index-elec" in n:
            d.index.update(lire_index(t))
        elif "puissance-max" in n:
            d.pmax.update(lire_jour_valeur(t))
        elif "conso-quotidienne" in n:
            d.quotidien.update(lire_jour_valeur(t))
        else:
            continue
        d.fichiers.append(nom)
    return d


def couleurs_depuis_index(index: Mapping[date, tuple[int, ...]]) -> dict[date, str]:
    """Couleur de chaque jour Tempo : l'index HP qui a le plus monté entre 0 h ce jour et 0 h le lendemain
    (les heures pleines, de 6 h à 22 h, appartiennent au jour Tempo). Sinon l'index HC du soir."""
    out = {}
    jours = sorted(index)
    for a, b in zip(jours, jours[1:]):
        if (b - a).days <= 1:
            continue
        # Trou dans les index (jours absents du fichier) : l'index HP qui a le plus monté sur tout le trou
        hp = {c: index[b][i] - index[a][i] for i, (c, t) in enumerate(COLONNES_INDEX) if t == "HP"}
        meilleur = max(hp, key=hp.get)
        if hp[meilleur] > 0:
            for k in range((b - a).days):
                out[a + timedelta(days=k)] = meilleur
    for j, v in index.items():
        suivant = index.get(j + timedelta(days=1))
        if not suivant:
            continue
        hp = {c: suivant[i] - v[i] for i, (c, t) in enumerate(COLONNES_INDEX) if t == "HP"}
        meilleur = max(hp, key=hp.get)
        if hp[meilleur] > 0:
            out[j] = meilleur
            continue
        apres = index.get(j + timedelta(days=2))  # HC de 22 h à 6 h : visibles le lendemain
        if apres:
            hc = {c: apres[i] - suivant[i] for i, (c, t) in enumerate(COLONNES_INDEX) if t == "HC"}
            meilleur = max(hc, key=hc.get)
            if hc[meilleur] > 0:
                out[j] = meilleur
    return out


def heures_creuses_datees(plages: str, avant: str = "", change_le: date | None = None) -> Callable[[datetime], bool]:
    """Contrat HC/HP : « cette demi-heure est-elle creuse ? », d'après les plages du logement. Si elles ont changé,
    `avant` donne celles d'avant le jour `change_le`. ValueError si une plage est illisible ou s'il manque l'un des deux."""
    actuelles = lire_plages(plages)
    if bool(avant.strip()) != bool(change_le):
        raise ValueError("Heures creuses modifiées : indiquez à la fois la date du changement et les anciennes heures creuses")
    anciennes = lire_plages(avant) if change_le else actuelles

    def creuse(debut: datetime) -> bool:
        local = debut.astimezone(PARIS)
        return dans_plages(local.time(), anciennes if change_le and local.date() < change_le else actuelles)
    return creuse


def _cles(correspondance: Mapping[str, tuple[str, str]]) -> dict[tuple[str, str], str]:
    """(couleur, tarif) → index ; un seul index (option base) : toute la consommation y va."""
    if len(correspondance) == 1:
        seul = next(iter(correspondance))
        return {(c, t): seul for c in COULEURS for t in ("HC", "HP")}
    return {v: k for k, v in correspondance.items()}


def complements_index(
    courbe: Mapping[datetime, float],
    couleurs: Mapping[date, str],
    index: Mapping[date, tuple[int, ...]],
    correspondance: Mapping[str, tuple[str, str]],
) -> list[tuple[datetime, str, float]]:
    """Jours de la période de la courbe où elle manque (en tout ou partie) : l'énergie manquante de chaque index,
    d'après les index EDF du jour (précision : le kWh), placée à la fin de la journée."""
    if not courbe:
        return []
    cle_de = _cles(correspondance)
    par_jour: dict[date, dict[str, float]] = {}
    nombre: dict[date, int] = {}
    for debut, w in courbe.items():
        j = debut.astimezone(PARIS).date()
        nombre[j] = nombre.get(j, 0) + 1
        couleur = couleurs.get(jour_tempo(debut))
        cle = cle_de.get((couleur, "HC" if est_heure_creuse_tempo(debut) else "HP")) if couleur else None
        if cle:
            par_jour.setdefault(j, {})
            par_jour[j][cle] = par_jour[j].get(cle, 0.0) + w * 0.5 / 1000
    premier, dernier = min(nombre), max(nombre)
    out = []
    j = premier
    while j <= dernier:
        d0, d1 = bornes_jour(j)
        attendu = round((d1 - d0) / DEMI_HEURE)
        if nombre.get(j, 0) < attendu and j in index and j + timedelta(days=1) in index:
            for i, ct in enumerate(COLONNES_INDEX):
                cle = cle_de.get(ct)
                manque = index[j + timedelta(days=1)][i] - index[j][i] - par_jour.get(j, {}).get(cle, 0.0)
                if cle and manque > 0:
                    out.append((d1, cle, manque))
        j += timedelta(days=1)
    return out


def releves_synthetiques(
    courbe: Mapping[datetime, float],
    couleurs: Mapping[date, str],
    correspondance: Mapping[str, tuple[str, str]],
    premiers_reels: Mapping[str, Releve | None],
    index: Mapping[date, tuple[int, ...]] | None = None,
    heure_creuse: Callable[[datetime], bool] = est_heure_creuse_tempo,
) -> tuple[dict[str, list[Releve]], dict[str, int]]:
    """Index par demi-heure reconstruits depuis la courbe, raccordés au premier relevé réel de chaque index.

    Retour : relevés par index (instants de fin de demi-heure) et compte des demi-heures écartées
    (couleur inconnue, ou après le premier relevé réel)."""
    cle_de = _cles(correspondance)
    # Fin du raccord : le plus ancien premier relevé réel parmi les six index (sinon : pas de raccord)
    debuts_reels = [r[0] for r in premiers_reels.values() if r]
    limite = min(debuts_reels) if debuts_reels else None
    ecartees = {"sans_couleur": 0, "apres_releves_reels": 0}
    # Demi-heures retenues, chacune attribuée à un index ; les six index ont un relevé à chaque fin de demi-heure
    # (inchangé s'ils n'ont pas consommé) : un jour importé est ainsi complet comme un jour relevé par le ZLinky.
    pas: list[tuple[datetime, str | None, float]] = []
    for debut in sorted(courbe):
        fin = debut + DEMI_HEURE
        if limite and fin > limite:
            ecartees["apres_releves_reels"] += 1
            continue
        couleur = couleurs.get(jour_tempo(debut))
        if not couleur:
            ecartees["sans_couleur"] += 1
            pas.append((fin, None, 0.0))  # temps connu, énergie non attribuée
            continue
        tarif = "HC" if heure_creuse(debut) else "HP"
        pas.append((fin, cle_de.get((couleur, tarif)), courbe[debut] * 0.5 / 1000))
    complements = complements_index(courbe, couleurs, index or {}, correspondance)
    ecartees["completees_par_index"] = len({fin for fin, _, _ in complements})
    pas += [x for x in complements if not limite or x[0] <= limite]
    pas.sort(key=lambda x: x[0])
    out: dict[str, list[Releve]] = {}
    if not pas:
        return out, ecartees
    for cle in correspondance:
        reel = premiers_reels.get(cle)
        total = sum(e for _, c, e in pas if c == cle)
        # Ancre : le premier relevé réel ; on remonte le temps en retirant l'énergie de chaque demi-heure
        valeur = reel[1] if reel else total
        serie: list[Releve] = []
        for fin, c, e in reversed(pas):
            serie.append((fin, round(valeur, 4)))
            if c == cle:
                valeur -= e
        serie.append((pas[0][0] - DEMI_HEURE, round(valeur, 4)))  # départ, avant la première demi-heure
        out[cle] = sorted(serie)
    return out, ecartees


def releves_index_journaliers(
    index: Mapping[date, tuple[int, ...]],
    correspondance: Mapping[str, tuple[str, str]],
    series: Mapping[str, list[Releve]],
    avant: date,
    premiers_reels: Mapping[str, Releve | None],
) -> dict[str, list[Releve]]:
    """Avant la courbe (date `avant`), un relevé par jour à 0 h tiré des index EDF (précision : le kWh).

    Ils sont décalés pour prolonger sans saut la série reconstruite depuis la courbe (ou le premier relevé réel)."""
    cle_de = _cles(correspondance)
    out: dict[str, list[Releve]] = {}
    for i, ct in enumerate(COLONNES_INDEX):
        cle = cle_de.get(ct)
        if not cle:
            continue
        ancre_jour = None
        ancre_valeur = None
        if series.get(cle) and avant in index:
            # la série ne bouge pas avant sa première demi-heure consommée : sa valeur à 0 h le jour `avant`
            ancre_jour, ancre_valeur = avant, series[cle][0][1]
        elif premiers_reels.get(cle):
            r = premiers_reels[cle]
            j = r[0].astimezone(PARIS).date()
            if j in index:
                ancre_jour, ancre_valeur = j, r[1]
        if ancre_jour is None:
            continue
        decalage = ancre_valeur - index[ancre_jour][i]
        out[cle] = sorted((datetime.combine(j, time(0), PARIS).astimezone(UTC), v[i] + decalage)
                          for j, v in index.items() if j < min(avant, ancre_jour))
    return out


def points_ccasn(courbe: Mapping[datetime, float], limite: datetime | None) -> list[Releve]:
    """Points de la courbe de charge, publiés comme CCASN à la fin de chaque demi-heure."""
    return sorted((d + DEMI_HEURE, w) for d, w in courbe.items() if limite is None or d + DEMI_HEURE <= limite)


def trous_ccasn(courbe: Mapping[datetime, float], reels: Iterable[Releve], debut: datetime) -> list[Releve]:
    """Demi-heures d'après `debut` que le compteur n'a pas données (ZLinky muet ou redémarré, qui publie alors 0).

    Décalées d'un rien : un 0 reçu pile à la demi-heure occupe déjà la place."""
    connues = courbe_compteur(reels)
    return sorted((d + DEMI_HEURE + timedelta(microseconds=1), w) for d, w in courbe.items() if w > 0 and d + DEMI_HEURE > debut and not connues.get(d))


def bilan_couleurs(couleurs: Mapping[date, str]) -> dict[str, int]:
    return {c: sum(1 for v in couleurs.values() if v == c) for c in COULEURS}


def jours_courbe(courbe: Iterable[datetime]) -> list[date]:
    return sorted({d.astimezone(PARIS).date() for d in courbe})
