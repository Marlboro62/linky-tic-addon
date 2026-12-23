"""Autoconsommation solaire : production des panneaux, export sur le réseau, part consommée sur place, économie.

Le Linky ne voit pas l'énergie consommée directement sous les panneaux. La production vient donc d'un compteur suivi
par Home Assistant (option `entite_production`, sinon les panneaux du tableau de bord Énergie), heure par heure ;
l'export est l'index d'injection du Linky (EAIT).
- Autoconsommé = production − export, jour par jour.
- Taux d'autoconsommation = autoconsommé / production ; part des besoins = autoconsommé / (autoconsommé + soutiré).
- Économie = autoconsommé × prix du kWh des heures où il a été consommé (couleur et tarif du moment, hors abonnement).
Un jour sans relevé d'export ou de soutirage ne compte pas dans les taux : ils porteraient sur des jours différents.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from datetime import date, datetime, time, timedelta
from typing import Any

from . import comparatif as cmp
from .decoupage import DEMI_HEURE, jour_local
from .prix import Grille
from .tarifs import est_heure_creuse_tempo, jour_tempo, PARIS

JOURS_AFFICHES = 60


def prix_heure(option: str, grille: Grille, couleurs: Mapping[date, str], plages: list[tuple[time, time]]) -> Callable[[datetime], float | None]:
    """Prix du kWh acheté pendant une heure, dans l'offre du compteur (une plage HC peut commencer à la demie)."""
    def prix(heure: datetime) -> float | None:
        total = 0.0
        for t in (heure, heure + DEMI_HEURE):
            if option == "TEMPO":
                couleur, creuse = couleurs.get(jour_tempo(t)), est_heure_creuse_tempo(t)
            else:  # hors Tempo, une seule « couleur » interne : la colonne Bleu
                couleur, creuse = "BLEU", option == "HC" and cmp.dans_plages(t.astimezone(PARIS).time(), plages)
            p = grille.prix(jour_local(t), couleur, "HC" if creuse else "HP")
            if p is None:
                return None
            total += p / 2
        return total
    return prix


def par_jour(production: Iterable[tuple[datetime, float]], export_jour: Mapping[date, float], export_heure: Mapping[datetime, float],
             soutire: Mapping[date, float | None], prix: Callable[[datetime], float | None]) -> dict[date, dict[str, float | None]]:
    """kWh produits, exportés et autoconsommés, kWh soutirés au réseau et économie de chaque jour."""
    heures: dict[date, list[tuple[datetime, float]]] = {}
    for h, kwh in production:
        heures.setdefault(jour_local(h), []).append((h, max(0.0, kwh)))
    out: dict[date, dict[str, float | None]] = {}
    for j, liste in sorted(heures.items()):
        produit = sum(k for _, k in liste)
        exporte = export_jour.get(j)
        auto = None if exporte is None else max(0.0, produit - exporte)
        euros: float | None = None
        if auto is not None:
            # Heures où l'énergie a été consommée sur place ; à défaut (export connu au jour seulement), heures de production
            poids = [(h, max(0.0, k - export_heure.get(h, 0.0))) for h, k in liste]
            poids = [(h, p) for h, p in poids if p > 0] or [(h, k) for h, k in liste if k > 0]
            total = sum(p for _, p in poids)
            valeurs = [(p, prix(h)) for h, p in poids] if auto > 0 else []
            if auto == 0:
                euros = 0.0
            elif total > 0 and all(v is not None for _, v in valeurs):
                euros = auto * sum(p * v for p, v in valeurs) / total  # type: ignore[operator]
        out[j] = {"produit": produit, "exporte": exporte, "auto": auto, "reseau": soutire.get(j), "euros": euros}
    return out


def cumul(jours: Iterable[Mapping[str, float | None]]) -> dict[str, Any]:
    """Totaux d'une période. Les taux ne portent que sur les jours où leurs deux termes sont connus."""
    l = list(jours)
    connus = [x for x in l if x["auto"] is not None]
    besoins = [x for x in connus if x["reseau"] is not None]
    prix = [x["euros"] for x in connus if x["euros"] is not None]

    def somme(liste: list, cle: str) -> float:
        return sum(x[cle] for x in liste)

    def part(a: float, b: float) -> float | None:
        return round(100 * a / b, 1) if b > 0.0005 else None

    auto_b = somme(besoins, "auto")
    return {"produit": round(somme(l, "produit"), 3) if l else None,
            "exporte": round(somme(connus, "exporte"), 3) if connus else None,
            "auto": round(somme(connus, "auto"), 3) if connus else None,
            "taux_auto": part(somme(connus, "auto"), somme(connus, "produit")),
            "part_besoins": part(auto_b, auto_b + somme(besoins, "reseau")),
            "euros": round(sum(prix), 2) if prix else None,
            "jours": len(l), "jours_sans_export": len(l) - len(connus), "jours_sans_prix": len(connus) - len(prix)}


def bilan(jours: Mapping[date, Mapping[str, float | None]], aujourdhui: date) -> dict[str, Any]:
    parmois: dict[str, list] = {}
    for j, x in sorted(jours.items()):
        parmois.setdefault(f"{j:%Y-%m}", []).append(x)
    hier = aujourdhui - timedelta(days=1)
    return {
        "jours": [{"jour": j, **cumul([x])} for j, x in sorted(jours.items()) if j > aujourdhui - timedelta(days=JOURS_AFFICHES)],
        "mois": [{"mois": m, **cumul(l)} for m, l in parmois.items()],
        "resume": {"aujourdhui": cumul([jours[aujourdhui]] if aujourdhui in jours else []),
                   "hier": cumul([jours[hier]] if hier in jours else []),
                   "mois": cumul(parmois.get(f"{aujourdhui:%Y-%m}", [])),
                   "annee": cumul(x for j, x in jours.items() if j.year == aujourdhui.year)},
    }
