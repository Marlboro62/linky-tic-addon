"""Historique journalier copié depuis MyElectricalData (page Consommation, bouton de chaque année).

Le bouton d'une année copie dans le presse-papiers un objet JSON : « consommation_kwh » (total de l'année) et
« interval_readings », une ligne par jour : {"date": "2023-01-31", "value_raw": 27150, "interval_length": "P1D",
"value_wh": 27150}. Plusieurs années peuvent être collées à la suite. Le bouton « Export JSON » du haut de la page ne
copie que les totaux annuels : il est refusé, avec l'explication.

Ces données donnent l'énergie de chaque jour, sans heure ni tarif.
"""

from __future__ import annotations

import json
import math
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import date
from typing import Any

KWH_MAX_JOUR = 1000  # au-delà, ce n'est pas la consommation d'un jour pour un Linky (36 kVA × 24 h = 864 kWh)
PREMIER_JOUR = date(2010, 1, 1)  # premiers Linky

AIDE = ("Dans MyElectricalData, page Consommation, cliquez sur la petite flèche de la carte d'une année "
        "(pas sur le bouton « Export JSON », qui ne donne que les totaux annuels), puis collez ici.")


@dataclass
class DonneesMed:
    jours: dict[date, float] = field(default_factory=dict)  # jour → kWh
    ecartes: int = 0  # jours vides ou impossibles


def _objets(texte: str) -> Iterator[Any]:
    """Valeurs JSON écrites l'une après l'autre (séparées par des espaces, des retours à la ligne ou des virgules)."""
    lecteur = json.JSONDecoder()
    i = 0
    while True:
        while i < len(texte) and (texte[i].isspace() or texte[i] in ",\ufeff"):
            i += 1
        if i >= len(texte):
            return
        try:
            valeur, i = lecteur.raw_decode(texte, i)
        except (json.JSONDecodeError, RecursionError):
            raise ValueError(f"Texte illisible : copie incomplète ? {AIDE}") from None
        yield from valeur if isinstance(valeur, list) else [valeur]


def _nombre(v: Any) -> float | None:
    if isinstance(v, bool):
        return None
    try:
        n = float(v)
    except (TypeError, ValueError, OverflowError):
        return None
    return n if math.isfinite(n) else None


def lire(texte: str, aujourd_hui: date) -> DonneesMed:
    """Texte collé (une ou plusieurs années) → kWh par jour, d'avant aujourd'hui."""
    d = DonneesMed()
    totaux_seuls = False
    for annee in _objets(texte):
        if not isinstance(annee, dict):
            raise ValueError(f"Données non reconnues. {AIDE}")
        if "production_kwh" in annee or "production_wh" in annee or "production" in annee:
            raise ValueError(f"Ces données sont celles de la production, pas de la consommation. {AIDE}")
        lectures = annee.get("interval_readings")
        if not isinstance(lectures, list) or not any(k in annee for k in ("consommation_kwh", "consommation_wh")):
            totaux_seuls = True
            continue
        jours: dict[date, float] = {}
        for l in lectures:
            if not isinstance(l, dict):
                d.ecartes += 1
                continue
            try:
                j = date.fromisoformat(str(l.get("date") or "")[:10])
            except ValueError:
                d.ecartes += 1
                continue
            wh = _nombre(l.get("value_wh"))
            # 0 : c'est ce que MyElectricalData écrit quand Enedis n'a pas donné la valeur du jour
            if wh is None or not 0 < wh / 1000 <= KWH_MAX_JOUR or not PREMIER_JOUR <= j < aujourd_hui:
                d.ecartes += 1
                continue
            pas = str(l.get("interval_length") or "P1D")
            jours[j] = wh / 1000 + (0.0 if pas == "P1D" else jours.get(j, 0.0))  # courbe : somme des créneaux du jour
        d.jours.update({j: round(v, 3) for j, v in jours.items()})
    if not d.jours:
        raise ValueError((f"Seulement des totaux annuels. {AIDE}" if totaux_seuls else f"Aucun jour trouvé. {AIDE}"))
    return d
