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
"""

from __future__ import annotations

import calendar
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import date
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
               abonnements: Iterable[tuple[date, float]] = ()) -> dict[str, Any]:
    """Bilan du mois qui commence le `mois` (1er du mois). `jours` : lignes de la table jour, par date.

    Abonnement : celui de l'offre choisie dans le catalogue (`abonnements` datés), sinon celui saisi avec la mensualité.
    """
    contrats = list(contrats)
    nb = calendar.monthrange(mois.year, mois.month)[1]
    fin = date(mois.year, mois.month, nb)
    kwh = hc = hp = cout = cout_hc = cout_hp = 0.0
    n_kwh = n_cout = 0
    couleurs = {"BLEU": 0, "BLANC": 0, "ROUGE": 0}
    for i in range(nb):
        j = date(mois.year, mois.month, i + 1)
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
    a_venir = mois > aujourd_hui
    en_cours = mois <= aujourd_hui <= fin
    c = contrat_du(contrats, mois)
    # Abonnement au prorata des jours quand il change en cours de mois (grille datée du 1er août, du 13 octobre…)
    abonnements = list(abonnements)
    parts = [abonnement_du(abonnements, date(mois.year, mois.month, i + 1)) for i in range(nb)]
    ab_offre = parts[-1]
    if any(p is not None for p in parts):
        defaut = c.abonnement if c else 0.0
        abonnement = sum(p if p is not None else defaut for p in parts) / nb
    else:
        abonnement = c.abonnement if c else 0.0
    mensualite = c.mensualite if c else None
    cout_estime = cout * nb / n_cout if n_cout else None
    total = cout_estime + abonnement if cout_estime is not None else None
    return {
        "mois": mois,
        "jours_mois": nb,
        "jours_donnees": n_kwh,
        "jours_couts": n_cout,
        "kwh": round(kwh, 3) if n_kwh else None,
        "hc_kwh": round(hc, 3) if n_kwh else None,
        "hp_kwh": round(hp, 3) if n_kwh else None,
        "kwh_estime": round(kwh * nb / n_kwh, 3) if n_kwh else None,
        "couleurs": couleurs,
        "cout": round(cout, 2) if n_cout else None,
        "cout_hc": round(cout_hc, 2) if n_cout else None,
        "cout_hp": round(cout_hp, 2) if n_cout else None,
        "cout_estime": round(cout_estime, 2) if cout_estime is not None else None,
        "estime": bool(n_cout) and n_cout < nb,
        "abonnement": round(abonnement, 2),
        "abonnement_source": "grille" if ab_offre is not None else ("saisi" if c else None),
        "total": round(total, 2) if total is not None else None,
        "mensualite": mensualite,
        "ecart": round(mensualite - total, 2) if mensualite is not None and total is not None else None,
        "statut": statut(total, mensualite),
        "en_cours": en_cours,
        "a_venir": a_venir,
    }


def bilan_periode(jours: Mapping[date, Mapping[str, Any]], contrats: Iterable[Contrat], debut: date, aujourd_hui: date,
                  abonnements: Iterable[tuple[date, float]] = ()) -> dict[str, Any]:
    """Douze mois à partir du mois de `debut` (début de la période de facturation), avec solde cumulé."""
    contrats = list(contrats)
    abonnements = list(abonnements)
    premier = date(debut.year, debut.month, 1)
    mois = [bilan_mois(jours, contrats, ajouter_mois(premier, k), aujourd_hui, abonnements) for k in range(12)]
    paye = cout = 0.0
    solde = 0.0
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
        m["solde"] = round(solde, 2)
    connus = [m for m in mois if not m["a_venir"] and m["total"] is not None]
    restants = [m for m in mois if m["a_venir"]]
    # Projection fin de période : mois à venir au coût moyen des mois connus, contre leurs mensualités
    projection = None
    if connus:
        moyen = sum(m["total"] for m in connus) / len(connus)
        projection = round(solde + sum((m["mensualite"] or 0) - moyen for m in restants), 2)
    return {
        "debut": premier,
        "mois": mois,
        "paye": round(paye, 2),
        "cout": round(cout, 2),
        "solde": round(solde, 2),
        "projection_fin": projection,
        "seuil": SEUIL,
    }
