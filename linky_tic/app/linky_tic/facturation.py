"""Détail estimé de la facture : énergie HT, accise, abonnement HT, TVA (comme MyElectricalData).

Les prix du catalogue sont TTC : les taxes y sont déjà comprises. On les en extrait, jour par jour, avec les
taux en vigueur ce jour-là :
- consommation TTC = (énergie HT + accise) × (1 + TVA) ;
- accise = kWh × taux d'accise (c€/kWh HT) ;
- abonnement TTC = abonnement HT × (1 + TVA de l'abonnement) ; la CTA reste comprise dans l'abonnement HT.
"""

from __future__ import annotations

import calendar
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import date
from typing import Any


@dataclass(frozen=True)
class Taux:
    debut: date
    accise: float  # c€/kWh HT
    tva: float  # % sur la consommation (et l'accise)
    tva_abonnement: float  # % sur l'abonnement


# Valeurs imprimées sur les grilles tarifaires EDF applicables au 15 septembre 2026
TAUX_DEFAUT = Taux(date(2026, 8, 1), 3.062, 20.0, 20.0)


def taux_du(taux: Iterable[Taux], jour: date) -> Taux:
    """Taux en vigueur ; avant la première date connue, la plus ancienne."""
    liste = sorted(taux, key=lambda t: t.debut) or [TAUX_DEFAUT]
    retenu = liste[0]
    for t in liste:
        if t.debut <= jour:
            retenu = t
    return retenu


def detail(jours: Iterable[Mapping[str, Any]], abonnement_du, taux: Iterable[Taux]) -> dict[str, Any] | None:
    """Détail sur les jours qui ont un coût. `abonnement_du(jour)` : abonnement mensuel TTC du jour (ou None)."""
    taux = list(taux)
    kwh = conso_ttc = accise = tva_conso = abo_ttc = abo_ht = 0.0
    n = 0
    accise_ponderee = 0.0
    for j in jours:
        if j.get("cout") is None or j.get("total_kwh") is None:
            continue
        jour = j["jour"]
        t = taux_du(taux, jour)
        n += 1
        k = float(j["total_kwh"])
        c = float(j["cout"])
        kwh += k
        conso_ttc += c
        a = k * t.accise / 100
        accise += a
        accise_ponderee += k * t.accise
        tva_conso += c - c / (1 + t.tva / 100)
        mensuel = abonnement_du(jour)
        if mensuel:
            jour_ttc = mensuel / calendar.monthrange(jour.year, jour.month)[1]
            abo_ttc += jour_ttc
            abo_ht += jour_ttc / (1 + t.tva_abonnement / 100)
    if not n:
        return None
    energie_ht = conso_ttc - tva_conso - accise
    tva_abo = abo_ttc - abo_ht
    total = conso_ttc + abo_ttc
    lignes = [
        {"cle": "energie", "libelle": "Énergie HT", "detail": "Fourniture et acheminement (TURPE)", "montant": energie_ht},
        {"cle": "accise", "libelle": "Accise sur l'électricité",
         "detail": f"{kwh:.0f} kWh × {accise_ponderee / kwh if kwh else 0:.3f} c€ HT en moyenne", "montant": accise},
        {"cle": "abonnement", "libelle": "Abonnement HT", "detail": "CTA comprise", "montant": abo_ht},
        {"cle": "tva", "libelle": "TVA", "detail": f"{tva_conso:.2f} € sur la consommation, {tva_abo:.2f} € sur l'abonnement",
         "montant": tva_conso + tva_abo},
    ]
    for l in lignes:
        l["part"] = round(l["montant"] / total * 100, 1) if total else 0.0
        l["montant"] = round(l["montant"], 2)
    return {
        "jours": n, "kwh": round(kwh, 3), "lignes": lignes, "total_ttc": round(total, 2),
        "taxes": round(accise + tva_conso + tva_abo, 2),
        "part_taxes": round((accise + tva_conso + tva_abo) / total * 100, 1) if total else 0.0,
        "abonnement_connu": abo_ttc > 0,
    }


def kwh_ttc(prix_ht: float, t: Taux) -> float:
    """Prix TTC du kWh à partir du prix HT imprimé sur une facture : (HT + accise) × (1 + TVA)."""
    return round((prix_ht + t.accise / 100) * (1 + t.tva / 100), 6)


def abonnement_ttc(ht: float, cta: float, t: Taux) -> float:
    """Abonnement mensuel TTC à partir du prix HT/mois d'une facture et de la CTA mensuelle (HT)."""
    return round((ht + cta) * (1 + t.tva_abonnement / 100), 4)
