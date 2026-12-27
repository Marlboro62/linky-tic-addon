"""Bilan par mois : consommation, coût, abonnement, comparés à la mensualité prélevée par le fournisseur.

Chaque mois :
- coût de la consommation = somme des coûts des jours (index × prix de la grille en vigueur) ;
- s'il manque des jours (mois en cours, add-on arrêté), le coût est estimé au prorata : coût des jours
  connus × jours du mois / jours connus ;
- coût total = coût de la consommation + abonnement mensuel ;
- statut : « economie » si le coût total est au moins 5 % sous la mensualité, « depassement » s'il la
  dépasse de plus de 5 %, sinon « normal ».

Le solde cumulé (mensualités payées − coûts) depuis le début de la période de facturation donne une
estimation de la régularisation : positif, le fournisseur vous doit ; négatif, vous lui devez.

La période commence au jour exact réglé (par exemple le 13/10) : le premier mois ne compte que les jours à partir de
ce jour, et les derniers jours de la période (du 1er au 12/10 de l'année suivante) forment une dernière ligne, sans
mensualité (celle d'octobre est déjà comptée sur la première). Les mois à venir sont estimés au coût du même mois
l'année précédente quand il est connu en entier, sinon au coût moyen par jour des mois connus de la période.

Date d'arrivée dans le logement (`arrivee`, facultative) : rien n'est compté, attendu ni estimé avant elle (ni énergie,
ni abonnement, ni mensualité d'un mois entièrement antérieur).
"""

from __future__ import annotations

import calendar
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any

SEUIL = 0.05


@dataclass(frozen=True)
class Contrat:
    debut: date  # premier mois concerné
    mensualite: float  # € prélevés chaque mois
    abonnement: float  # € TTC par mois


def contrat_du(contrats: Iterable[Contrat], jour: date) -> Contrat | None:
    retenu = None
    for c in sorted(contrats, key=lambda c: c.debut):
        if c.debut <= jour:
            retenu = c
    return retenu


def statut(total: float | None, mensualite: float | None, seuil: float = SEUIL) -> str | None:
    if total is None or not mensualite or mensualite <= 0:
        return None
    r = total / mensualite
    if r <= 1 - seuil:
        return "economie"
    if r > 1 + seuil:
        return "depassement"
    return "normal"


def ajouter_mois(j: date, n: int) -> date:
    m = j.month - 1 + n
    return date(j.year + m // 12, m % 12 + 1, 1)


def abonnement_du(abonnements: Iterable[tuple[date, float]], jour: date) -> float | None:
    retenu = None
    for debut, montant in sorted(abonnements):
        if debut <= jour:
            retenu = montant
    return retenu


def bilan_mois(jours: Mapping[date, Mapping[str, Any]], contrats: Iterable[Contrat], mois: date, aujourd_hui: date,
               abonnements: Iterable[tuple[date, float]] = (), du: date | None = None,
               au: date | None = None, arrivee: date | None = None) -> dict[str, Any]:
    """Bilan du mois qui commence le `mois` (1er du mois). `jours` : lignes de la table jour, par date.

    `du` / `au` : bornes de la période de facturation, quand elle commence ou finit en cours de mois ; seuls les jours
    entre les deux comptent (consommation, estimation au prorata, abonnement au prorata).
    Abonnement : celui de l'offre choisie dans le catalogue (`abonnements` datés), sinon celui saisi avec la mensualité.
    """
    contrats = list(contrats)
    nb = calendar.monthrange(mois.year, mois.month)[1]
    fin = date(mois.year, mois.month, nb)
    dans = [date(mois.year, mois.month, i + 1) for i in range(nb)]
    avant = arrivee is not None and arrivee > (au or fin)  # mois terminé avant l'arrivée dans le logement
    if arrivee is not None and arrivee > (du or mois):
        du = arrivee
    dans = [j for j in dans if (du is None or j >= du) and (au is None or j <= au)]
    nb_periode = len(dans)
    kwh = hc = hp = cout = cout_hc = cout_hp = 0.0
    n_kwh = n_cout = 0
    couleurs = {"BLEU": 0, "BLANC": 0, "ROUGE": 0}
    for j in dans:
        if j >= aujourd_hui:
            break
        r = jours.get(j)
        if not r or r.get("total_kwh") is None:
            continue
        n_kwh += 1
        kwh += r["total_kwh"] or 0
        hc += r.get("hc_kwh") or 0
        hp += r.get("hp_kwh") or 0
        if r.get("couleur") in couleurs:
            couleurs[r["couleur"]] += 1
        if r.get("cout") is not None:
            n_cout += 1
            cout += r["cout"]
            cout_hc += r.get("cout_hc") or 0
            cout_hp += r.get("cout_hp") or 0
    debut_effectif = dans[0] if dans else mois
    a_venir = debut_effectif > aujourd_hui
    en_cours = debut_effectif <= aujourd_hui <= (dans[-1] if dans else fin)
    c = contrat_du(contrats, mois)
    # Abonnement au prorata des jours : quand il change en cours de mois (grille datée du 1er août, du 13 octobre…)
    # et quand la période ne couvre qu'une partie du mois
    abonnements = list(abonnements)
    parts = {j: abonnement_du(abonnements, j) for j in dans}
    ab_offre = parts[dans[-1]] if dans else None
    defaut = c.abonnement if c else 0.0
    abonnement = sum(p if p is not None else defaut for p in parts.values()) / nb
    mensualite = c.mensualite if c and not avant else None
    cout_estime = cout * nb_periode / n_cout if n_cout else None
    total = cout_estime + abonnement if cout_estime is not None else None
    partiel = nb_periode < nb
    return {
        "mois": mois,
        "jours_mois": nb_periode,
        "du": dans[0] if partiel and du is not None and dans else None,
        "au": dans[-1] if partiel and au is not None and dans else None,
        "jours_donnees": n_kwh,
        "jours_couts": n_cout,
        "kwh": round(kwh, 3) if n_kwh else None,
        "hc_kwh": round(hc, 3) if n_kwh else None,
        "hp_kwh": round(hp, 3) if n_kwh else None,
        "kwh_estime": round(kwh * nb_periode / n_kwh, 3) if n_kwh else None,
        "couleurs": couleurs,
        "cout": round(cout, 2) if n_cout else None,
        "cout_hc": round(cout_hc, 2) if n_cout else None,
        "cout_hp": round(cout_hp, 2) if n_cout else None,
        "cout_estime": round(cout_estime, 2) if cout_estime is not None else None,
        "estime": bool(n_cout) and n_cout < nb_periode,
        "abonnement": round(abonnement, 2),
        "abonnement_source": "grille" if ab_offre is not None else ("saisi" if c else None),
        "total": round(total, 2) if total is not None else None,
        "mensualite": mensualite,
        "ecart": round(mensualite - total, 2) if mensualite is not None and total is not None else None,
        "statut": statut(total, mensualite),
        "en_cours": en_cours,
        "a_venir": a_venir,
        "avant_arrivee": avant,
    }


def un_an_avant(j: date) -> date:
    try:
        return j.replace(year=j.year - 1)
    except ValueError:  # 29 février
        return date(j.year - 1, 2, 28)


def fin_de_periode(debut: date) -> date:
    """Veille du même jour un an plus tard (le 29/02 devient le 28/02)."""
    try:
        return debut.replace(year=debut.year + 1) - timedelta(days=1)
    except ValueError:
        return date(debut.year + 1, 2, 28)


def bilan_periode(jours: Mapping[date, Mapping[str, Any]], contrats: Iterable[Contrat], debut: date, aujourd_hui: date,
                  abonnements: Iterable[tuple[date, float]] = (), arrivee: date | None = None) -> dict[str, Any]:
    """Période de facturation d'un an à partir du jour `debut`, mois par mois, avec solde cumulé et régularisation.

    `jours` doit aussi couvrir l'année précédente : les mois à venir sont estimés au coût du même mois un an avant.
    """
    contrats = list(contrats)
    abonnements = list(abonnements)
    premier = date(debut.year, debut.month, 1)
    fin = fin_de_periode(debut)
    mois = [bilan_mois(jours, contrats, ajouter_mois(premier, k), aujourd_hui, abonnements,
                       du=debut if k == 0 else None, arrivee=arrivee) for k in range(12)]
    if debut.day != 1:
        # Derniers jours de la période (du 1er au 12/10 pour une période du 13/10) : pas de mensualité, celle de ce
        # mois-là est comptée sur la première ligne
        m = bilan_mois(jours, contrats, ajouter_mois(premier, 12), aujourd_hui, abonnements, au=fin, arrivee=arrivee)
        m.update(mensualite=None, ecart=None, statut=None)
        mois.append(m)
    paye = cout = 0.0
    solde = 0.0
    emmenage = bool(contrats) and arrivee is not None and debut <= arrivee <= fin
    for m in mois:
        if m["a_venir"]:
            m["solde"] = None
            continue
        if m["mensualite"] is not None:
            paye += m["mensualite"]
        if m["total"] is not None:
            cout += m["total"]
        if m["mensualite"] is not None and m["total"] is not None:
            solde += m["mensualite"] - m["total"]
        elif m["total"] is not None and ((m is mois[-1] and len(mois) == 13 and contrat_du(contrats, m["mois"])) or emmenage):
            # Derniers jours de la période (leur mensualité est déjà comptée), ou jours entre l'arrivée dans le logement
            # et la première mensualité : rien n'a été payé pour eux, leur coût reste à déduire
            solde -= m["total"]
        m["solde"] = round(solde, 2)
    connus = [m for m in mois if not m["a_venir"] and m["total"] is not None]
    restants = [m for m in mois if m["a_venir"]]
    # Régularisation : chaque mois à venir au coût du même mois un an avant s'il est connu en entier, sinon au coût
    # moyen par jour des mois connus de la période ; comparé à sa mensualité
    projection = None
    sources = set()
    if connus:
        par_jour = sum(m["total"] for m in connus) / sum(m["jours_mois"] for m in connus)
        projection = solde
        for m in restants:
            du = m["du"] or m["mois"]
            au = m["au"] or date(m["mois"].year, m["mois"].month, calendar.monthrange(m["mois"].year, m["mois"].month)[1])
            ref = bilan_mois(jours, contrats, un_an_avant(m["mois"]), aujourd_hui, abonnements,
                             du=un_an_avant(du), au=un_an_avant(au))
            # Avant l'arrivée dans le logement, l'an dernier ne dit rien : ce n'était pas la même consommation
            connu = arrivee is None or un_an_avant(du) >= arrivee
            if connu and ref["total"] is not None and not ref["estime"] and ref["jours_couts"] == ref["jours_mois"]:
                m["projection"], m["projection_source"] = ref["total"], "an_dernier"
            else:
                m["projection"], m["projection_source"] = round(par_jour * m["jours_mois"], 2), "moyenne"
            sources.add(m["projection_source"])
            projection += (m["mensualite"] or 0) - m["projection"]
        projection = round(projection, 2)
    return {
        "debut": debut,
        "fin": fin,
        "mois": mois,
        "paye": round(paye, 2),
        "cout": round(cout, 2),
        "solde": round(solde, 2),
        "projection_fin": projection,
        "projection_source": ("an_dernier" if sources == {"an_dernier"} else "moyenne" if sources == {"moyenne"}
                              else "mixte" if sources else None),
        "seuil": SEUIL,
    }
