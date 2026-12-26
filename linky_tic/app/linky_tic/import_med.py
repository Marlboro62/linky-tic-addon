"""Historique journalier de MyElectricalData : sa base de données, ou une année copiée depuis la page Consommation.

La base est un fichier SQLite : « cache.db » en version 1, « myelectricaldata.db » en version 2. Elle contient aussi les
jetons d'accès de l'utilisateur : seuls les totaux journaliers de consommation y sont lus.

Le bouton d'une année copie dans le presse-papiers un objet JSON : « consommation_kwh » (total de l'année) et
« interval_readings », une ligne par jour : {"date": "2023-01-31", "value_raw": 27150, "interval_length": "P1D",
"value_wh": 27150}. Plusieurs années peuvent être collées à la suite. Le bouton « Export JSON » du haut de la page ne
copie que les totaux annuels : il est refusé, avec l'explication.

Ces données donnent l'énergie de chaque jour, sans heure ni tarif.
"""

from __future__ import annotations

import json
import math
import sqlite3
from collections.abc import Iterator
from dataclasses import dataclass, field
from contextlib import closing
from datetime import date
from pathlib import Path
from typing import Any

KWH_MAX_JOUR = 1000  # au-delà, ce n'est pas la consommation d'un jour pour un Linky (36 kVA × 24 h = 864 kWh)
PREMIER_JOUR = date(2010, 1, 1)  # premiers Linky

AIDE = ("Dans MyElectricalData, page Consommation, cliquez sur la petite flèche de la carte d'une année "
        "(pas sur le bouton « Export JSON », qui ne donne que les totaux annuels), puis collez ici.")


AIDE_BASE = ("Choisissez « cache.db » (MyElectricalData v1) ou « myelectricaldata.db » (v2), "
             "copié pendant que MyElectricalData est arrêté.")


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


def lire_base(chemin: Path, aujourd_hui: date, prm: str | None = None) -> DonneesMed:
    """Base SQLite de MyElectricalData (v1 ou v2) → kWh par jour, d'avant aujourd'hui. Le fichier n'est jamais modifié."""
    with chemin.open("rb") as f:
        if f.read(16) != b"SQLite format 3\x00":
            raise ValueError(f"Ce fichier n'est pas une base de MyElectricalData. {AIDE_BASE}")
    try:
        # immutable : lue sans verrou ni journal, même si elle vient d'une copie faite sans son fichier -wal
        with closing(sqlite3.connect(f"{chemin.absolute().as_uri()}?mode=ro&immutable=1", uri=True)) as c:
            tables = {n for (n,) in c.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
            if "consumption_daily" in tables:  # v1 : un jour en échec y est noté 0, ou marqué
                sql = ("SELECT usage_point_id, date, CASE WHEN blacklist = 0 AND fail_count = 0 THEN value END "
                       "FROM consumption_daily")
            elif "consumption_data" in tables:
                sql = "SELECT usage_point_id, date, value FROM consumption_data WHERE granularity = 'daily'"
            else:
                raise ValueError(f"Aucune consommation journalière dans ce fichier. {AIDE_BASE}")
            compteurs: dict[str, DonneesMed] = {}
            for pdl, jour, wh in c.execute(sql):
                d = compteurs.setdefault(str(pdl), DonneesMed())
                j, wh = _jour(jour), _nombre(wh)
                if j is None or wh is None or not 0 < wh / 1000 <= KWH_MAX_JOUR or not PREMIER_JOUR <= j < aujourd_hui:
                    d.ecartes += 1
                else:
                    d.jours[j] = round(wh / 1000, 3)
    except (sqlite3.Error, UnicodeError):
        raise ValueError(f"Base illisible : copie incomplète, ou faite pendant que MyElectricalData écrivait ? {AIDE_BASE}") from None
    compteurs = {p: d for p, d in compteurs.items() if d.jours}
    if not compteurs:
        raise ValueError("Aucun jour de consommation dans cette base")
    if len(compteurs) == 1:
        return next(iter(compteurs.values()))
    if prm in compteurs:
        return compteurs[prm]
    raise ValueError(f"Cette base contient {len(compteurs)} compteurs, et aucun n'est celui de Linky TIC : rien n'a été importé")


def _jour(v: Any) -> date | None:
    try:
        return date.fromisoformat(str(v or "")[:10])
    except ValueError:
        return None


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
            j = _jour(l.get("date"))
            if j is None:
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
