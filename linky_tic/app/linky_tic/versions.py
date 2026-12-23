"""Retard de version : les versions publiées sur GitHub, comparées à celle qui tourne.

Lecture publique, sans compte ; rien n'est envoyé. Une version stable n'est comparée qu'aux versions stables ; une bêta
l'est à toutes, car la version stable qui la suit est aussi une mise à jour pour elle.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from typing import Any

import aiohttp

URL = "https://api.github.com/repos/Marlboro62/linky-tic-addon/releases?per_page=100"


def cle(version: str) -> tuple[int, int, int, float] | None:
    """Ordre des versions : 2.1.2 < 2.2.0-beta9 < 2.2.0-beta13 < 2.2.0. None si le numéro n'est pas reconnu."""
    m = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)(?:-beta(\d+))?", version.strip())
    return (int(m[1]), int(m[2]), int(m[3]), float(m[4] or "inf")) if m else None


def lire(publications: Iterable[Mapping[str, Any]]) -> list[str]:
    """Numéros des versions publiées (brouillons exclus), sans le « v »."""
    return [n for p in publications if not p.get("draft") and cle(n := str(p.get("tag_name") or "").removeprefix("v"))]


def retard(actuelle: str, publiees: Iterable[str]) -> dict[str, Any] | None:
    """{"derniere", "retard"} : dernière version et nombre de versions sorties depuis l'actuelle ; None si inconnu."""
    ici = cle(actuelle)
    suivies = {k: v for v in publiees if (k := cle(v)) and ici and (k[3] == float("inf") or ici[3] != float("inf"))}
    if not ici or not suivies:
        return None
    plus_recentes = [k for k in suivies if k > ici]
    return {"derniere": suivies[max(plus_recentes)] if plus_recentes else actuelle, "retard": len(plus_recentes)}


async def telecharger() -> list[str]:
    async with aiohttp.ClientSession() as s, s.get(URL, headers={"Accept": "application/vnd.github+json", "User-Agent": "linky-tic"},
                                                   timeout=aiohttp.ClientTimeout(total=30)) as r:
        r.raise_for_status()
        return lire(await r.json())
