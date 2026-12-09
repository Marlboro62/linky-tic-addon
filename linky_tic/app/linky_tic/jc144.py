"""Export CSV pour le comparateur d'offres de JC144 (github.com/JC144/EDF_Simulateur_Prix,
comparateur-abonnements-electricite.fr).

Format de son lecteur « conso-courbe-30min » (scripts/parsers/enedisCourbeParser.js), celui que produit
son script d'export Enedis (scripts/enedis-export/snippet.js) :

    conso-courbe-30min_<PRM>_<AAAAMMJJ>-<AAAAMMJJ>.csv      ← le nom choisit le lecteur
    Courbe de charge Linky (pas 30 min) - PRM <PRM>
    Horodate fin de pas;Puissance moyenne (W)
    2026-12-07T00:30:00;356                                  ← heure locale de fin de pas, W entiers
    …

Le simulateur déduit le pas du nombre de points du jour (points ÷ 24, arrondi vers le bas) : un jour
incomplet fausserait sa consommation. Seuls les jours complets sont exportés, toujours en 48 lignes :
- passage à l'heure d'été (46 demi-heures) : les deux demi-heures qui n'existent pas valent 0 W ;
- passage à l'heure d'hiver (50 demi-heures) : les deux demi-heures de même horodatage local sont réunies
  (puissances additionnées, l'énergie de la journée est conservée).
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from datetime import date, datetime, timedelta
from typing import Any

from .decoupage import DEMI_HEURE, bornes_jour
from .tarifs import PARIS


def puissance_w(p: Mapping[str, Any]) -> float | None:
    """Courbe de charge du Linky (CCASN) si connue, sinon d'après les index."""
    if p.get("w_ccasn") is not None:
        return float(p["w_ccasn"])
    if p.get("kwh") is not None:
        return float(p["kwh"]) * 2000
    return None


def etiquette_fin(debut: datetime) -> tuple[date, str]:
    """(jour, « AAAA-MM-JJTHH:MM:00 ») de la fin de la demi-heure, en heure locale ; minuit = fin du jour."""
    fin = (debut + DEMI_HEURE).astimezone(PARIS)
    jour = fin.date() if (fin.hour, fin.minute) != (0, 0) else fin.date() - timedelta(days=1)
    return jour, fin.strftime("%Y-%m-%dT%H:%M:00")


def jours_complets(points: Iterable[Mapping[str, Any]]) -> dict[date, list[tuple[str, int]]]:
    """Par jour complet (toutes ses demi-heures réelles connues), ses 48 lignes (étiquette, W)."""
    par_debut = {p["debut"]: w for p in points if (w := puissance_w(p)) is not None}
    if not par_debut:
        return {}
    j = min(par_debut).astimezone(PARIS).date() - timedelta(days=1)
    dernier = max(par_debut).astimezone(PARIS).date() + timedelta(days=1)
    out: dict[date, list[tuple[str, int]]] = {}
    while j <= dernier:
        d0, d1 = bornes_jour(j)
        t, valeurs, complet = d0, {}, True
        while t < d1:
            if t not in par_debut:
                complet = False
                break
            _, cle = etiquette_fin(t)
            valeurs[cle] = valeurs.get(cle, 0.0) + par_debut[t]  # heure d'hiver : même étiquette, énergie additionnée
            t += DEMI_HEURE
        if complet:
            lignes = []
            for k in range(1, 49):  # 00:30 … 24:00 (écrit 00:00 du lendemain)
                fin = datetime(j.year, j.month, j.day) + timedelta(minutes=30 * k)
                cle = fin.strftime("%Y-%m-%dT%H:%M:00")
                lignes.append((cle, round(valeurs.get(cle, 0.0))))  # heure d'été : demi-heure absente = 0 W
            out[j] = lignes
        j += timedelta(days=1)
    return out


def construire(points: Iterable[Mapping[str, Any]], prm: str) -> tuple[str, str, int] | None:
    """(nom du fichier, contenu, nombre de jours) ; None si aucun jour complet."""
    jours = jours_complets(points)
    if not jours:
        return None
    premier, dernier = min(jours), max(jours)
    nom = f"conso-courbe-30min_{prm}_{premier:%Y%m%d}-{dernier:%Y%m%d}.csv"
    lignes = [f"Courbe de charge Linky (pas 30 min) - PRM {prm}", "Horodate fin de pas;Puissance moyenne (W)"]
    for j in sorted(jours):
        lignes += [f"{cle};{w}" for cle, w in jours[j]]
    return nom, "\n".join(lignes) + "\n", len(jours)
