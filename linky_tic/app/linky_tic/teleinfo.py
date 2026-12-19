"""Téléinfo historique lue par un Eco-Devices (intégration ecodevices) : le tarif en cours, la couleur de demain,
l'option et la puissance souscrite sont des attributs de l'entité de puissance (« Téléinfo 1 »), pas des entités."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from .tarifs import lire_ltarf, option_depuis_ngtf

_DEMAIN = {"BLEU": "BLEU", "BLAN": "BLANC", "ROUG": "ROUGE"}
_PERIODE = {"HC": "HEURE CREUSE", "HP": "HEURE PLEINE", "TH": "BASE"}
_OFFRE = {"TEMPO": "TEMPO", "HC": "H PLEINE/CREUSE", "BASE": "BASE"}


@dataclass(frozen=True)
class Teleinfo:
    ltarf: str | None = None  # « HP BLEU », « HEURE CREUSE »… comme en mode standard
    ngtf: str | None = None
    demain: str | None = None
    pref: float | None = None  # kVA


def _texte(v: Any) -> str:
    return str(v or "").strip().upper()


def _nombre(v: Any) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0.0


def lire(attributs: Mapping[str, Any] | None) -> Teleinfo | None:
    """Attributs de l'entité de puissance → Teleinfo ; None s'ils ne viennent pas d'un Eco-Devices."""
    a = attributs or {}
    ptec, optarif = _texte(a.get("type_heures")), _texte(a.get("option_tarifaire"))
    if not ptec and not optarif:
        return None
    ct = lire_ltarf(ptec)
    # ISOUSC : 5 A par kVA, par phase (en triphasé, les trois phases ont un IMAX)
    phases = 3 if _nombre(a.get("intensite_max_ph2")) and _nombre(a.get("intensite_max_ph3")) else 1
    return Teleinfo(
        ltarf=f"{ct[1]} {ct[0]}" if ct else _PERIODE.get(ptec.rstrip(". ")),
        ngtf=_OFFRE.get(option_depuis_ngtf(optarif) or ""),
        demain=_DEMAIN.get(_texte(a.get("type_heures_demain"))[:4]),
        pref=_nombre(a.get("souscription")) * phases / 5 or None,
    )
