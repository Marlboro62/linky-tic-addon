"""Lecture des réponses de Home Assistant (historique et statistiques long terme) en relevés.

Sert au premier import et au rattrapage des trous au démarrage :
- `recorder/statistics_during_period` (statistiques horaires des index) :
  {"sensor.lixee_easf01": [{"start": 1793487600000, "end": …, "state": 14242.99, "sum": …}, …]}
  « state » est la valeur de l'index à la fin de l'heure : relevé à l'instant « end ».
- `history/history_during_period` (minimal_response, no_attributes) :
  {"sensor.lixee_ccasn": [{"s": "318", "lu": 1796710000.12}, …]} ; selon les versions, « lc », « lu »,
  « state », « last_changed », « last_updated », en secondes, millisecondes ou ISO 8601.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping
from datetime import UTC, datetime, timedelta
from typing import Any

from .decoupage import Releve

ETATS_INVALIDES = {"unknown", "unavailable", "none", "", "null"}


def instant(valeur: Any) -> datetime | None:
    """Epoch (s ou ms) ou ISO 8601 → datetime UTC."""
    if valeur is None:
        return None
    if isinstance(valeur, (int, float)):
        x = float(valeur)
        if x > 1e11:  # millisecondes
            x /= 1000
        return datetime.fromtimestamp(x, UTC)
    s = str(valeur).strip()
    if not s:
        return None
    try:
        x = float(s)
        return instant(x)
    except ValueError:
        pass
    try:
        d = datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=UTC)
    return d.astimezone(UTC)


def nombre(valeur: Any) -> float | None:
    if valeur is None:
        return None
    if isinstance(valeur, str) and valeur.strip().lower() in ETATS_INVALIDES:
        return None
    try:
        x = float(valeur)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(x) or math.isinf(x) else x


# Unité attendue de chaque grandeur numérique : index en kWh, puissances apparentes en VA, puissance active en W.
# Une entité publiée dans une autre unité (index en Wh, puissance en kVA…) est convertie.
_ENERGIE = {"wh": 0.001, "kwh": 1.0, "mwh": 1000.0}
_APPARENTE = {"va": 1.0, "kva": 1000.0}
_ACTIVE = {"w": 1.0, "kw": 1000.0}
UNITES = {**{g: _ENERGIE for g in ("easf01", "easf02", "easf03", "easf04", "easf05", "easf06", "east", "eait")},
          "smaxsn": _APPARENTE, "smaxsn_1": _APPARENTE, "sinsts": _APPARENTE, "ccasn": _ACTIVE}


def facteur_unite(grandeur: str, unite: Any) -> float:
    """Facteur vers l'unité attendue (kWh, VA, W) ; 1 si l'unité est absente ou inconnue."""
    if not unite:
        return 1.0
    return UNITES.get(grandeur, {}).get(str(unite).strip().lower().replace(" ", ""), 1.0)


def etats(entrees: Iterable[Mapping[str, Any]]) -> list[tuple[datetime, str]]:
    """Entrées d'historique HA → [(instant UTC, état brut)], triées, sans états inconnus.

    En réponse minimale, HA n'envoie « lc » que s'il diffère de « lu » : l'instant retenu est
    last_changed s'il est là, sinon last_updated.
    """
    out = []
    for e in entrees:
        etat = e.get("s", e.get("state"))
        if etat is None or str(etat).strip().lower() in ETATS_INVALIDES:
            continue
        t = instant(e.get("lc", e.get("last_changed", e.get("lu", e.get("last_updated")))))
        if t is None:
            continue
        out.append((t, str(etat)))
    out.sort(key=lambda r: r[0])
    return out


def etats_avec_restauration(entrees: Iterable[Mapping[str, Any]]) -> list[tuple[datetime, str, bool]]:
    """Comme `etats`, avec un drapeau « restauration » : la valeur suit un état « unavailable » ou « unknown ».

    Le ZLinky n'envoie pas de lui-même STGE, LTARF ni SMAXSN-1 (attributs en lecture seule) : au retour du
    ZLinky, Home Assistant republie la dernière valeur connue, qui peut dater de la veille.
    """
    brutes = []
    for e in entrees:
        etat = e.get("s", e.get("state"))
        t = instant(e.get("lc", e.get("last_changed", e.get("lu", e.get("last_updated")))))
        if t is not None:
            brutes.append((t, None if etat is None else str(etat)))
    brutes.sort(key=lambda r: r[0])
    out = []
    precedent_invalide = False
    for t, etat in brutes:
        invalide = etat is None or etat.strip().lower() in ETATS_INVALIDES
        if not invalide:
            out.append((t, etat, precedent_invalide))
        precedent_invalide = invalide
    return out


def sans_ephemeres(textes: Iterable[tuple[datetime, str]], duree: timedelta = timedelta(seconds=60)) -> list[tuple[datetime, str]]:
    """Sans les valeurs remplacées par une autre en moins d'une minute : au redémarrage de Home Assistant, le broker MQTT
    redonne un ancien message du ZLinky, une seconde avant le bon."""
    l = list(textes)
    return [(t, v) for i, (t, v) in enumerate(l) if i + 1 == len(l) or l[i + 1][1] == v or l[i + 1][0] - t >= duree]


def releves_historique(entrees: Iterable[Mapping[str, Any]]) -> list[Releve]:
    return [(t, v) for t, s in etats(entrees) if (v := nombre(s)) is not None]


def releves_statistiques(lignes: Iterable[Mapping[str, Any]]) -> list[Releve]:
    """Statistiques horaires (ou 5 min) d'un index → relevés à la fin de chaque période."""
    out = []
    for l in lignes:
        v = nombre(l.get("state"))
        if v is None:
            continue
        fin = instant(l.get("end"))
        if fin is None:
            debut = instant(l.get("start"))
            if debut is None:
                continue
            fin = debut + timedelta(hours=1)
        out.append((fin, v))
    out.sort(key=lambda r: r[0])
    return out


def fusionner(*series: Iterable[Releve]) -> list[Releve]:
    """Réunit plusieurs sources de relevés d'un même index (doublons d'instant retirés)."""
    vus: dict[datetime, float] = {}
    for s in series:
        for t, v in s:
            vus[t] = max(v, vus.get(t, v))
    return sorted(vus.items())
