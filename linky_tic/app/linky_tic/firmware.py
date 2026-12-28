"""Firmware du ZLinky : version installée, comparée à celles que LiXee publie sur GitHub.

Lecture seule : Linky TIC signale une mise à jour, il ne la lance jamais (c'est le rôle de Zigbee2MQTT ou de ZHA).
Lecture publique, sans compte ; rien n'est envoyé. Les préversions de LiXee ne comptent pas.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from typing import Any

import aiohttp

URL = "https://api.github.com/repos/fairecasoimeme/Zlinky_TIC/releases?per_page=100"
PAGE = "https://github.com/fairecasoimeme/Zlinky_TIC/releases"


def numero(texte: Any) -> int | None:
    """« 4000-0017 » (Zigbee2MQTT), « 0x00000011 » (ZHA) ou « 17 » → 17 ; None si le format n'est pas reconnu."""
    t = str(texte or "").strip()
    if m := re.fullmatch(r"\d{4}-(\d{4})\D*", t):
        return int(m[1]) or None
    if re.fullmatch(r"0x[0-9a-fA-F]{1,8}", t):
        n = int(t, 16)
        return n if 0 < n < 1000 else None
    return int(t) or None if re.fullmatch(r"\d{1,3}", t) else None


def du_registre(appareil: Mapping[str, Any]) -> int | None:
    """Version d'un appareil du registre de Home Assistant ; None si ce n'est pas un ZLinky (Eco-Devices…)."""
    noms = " ".join(str(appareil.get(k) or "") for k in ("model", "model_id", "manufacturer"))
    return numero(appareil.get("sw_version")) if re.search(r"zlinky|lixee", noms, re.I) else None


def lire(publications: Iterable[Mapping[str, Any]]) -> list[int]:
    """Numéros des versions stables publiées : « v18.0 » → 18."""
    out = set()
    for p in publications:
        m = re.fullmatch(r"[vV]?(\d+)(?:\.\d+)*", str(p.get("tag_name") or ""))
        if m and not p.get("draft") and not p.get("prerelease"):
            out.add(int(m[1]))
    return sorted(out)


# Versions dont un défaut est signalé chez LiXee, pour les contrats à plusieurs tarifs
SIGNALEES = {18: "https://github.com/fairecasoimeme/Zlinky_TIC/issues/418"}  # valeurs figées après le passage en HC


def resume(installe: int | None, publiees: Iterable[int], option: str = "BASE") -> dict[str, Any] | None:
    """Version installée, dernière publiée et nombre de versions de retard ; None si l'installée est inconnue.
    « alerte » (lien) si la dernière version a un défaut signalé qui concerne cette option tarifaire."""
    if not installe:
        return None
    publiees = list(publiees)
    r = {"installe": installe, "derniere": max([installe, *publiees]) if publiees else None,
         "retard": sum(v > installe for v in publiees), "page": PAGE}
    if option != "BASE" and (lien := SIGNALEES.get(r["derniere"] or installe)):
        r["alerte"] = lien
    return r


async def telecharger() -> list[int]:
    async with aiohttp.ClientSession() as s, s.get(URL, headers={"Accept": "application/vnd.github+json", "User-Agent": "linky-tic"},
                                                   timeout=aiohttp.ClientTimeout(total=30)) as r:
        r.raise_for_status()
        return lire(await r.json())
