"""Couleurs Tempo publiées par RTE (open data public, sans clé ni compte).

Même source que la page « Calendrier des offres de fourniture de type Tempo » de services-rte.com :
`tempoLight` donne la couleur du jour et, dès l'annonce (vers 10 h 40), celle du lendemain, par exemple
{"values": {"2026-12-08": "RED", "2026-12-08-fallback": "false", "2026-12-09": "WHITE", ...}}.
Le compteur, lui, ne reçoit la couleur du lendemain d'Enedis qu'à 20 h, et parfois pas du tout.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import date

import aiohttp

URL_TEMPO = "https://www.services-rte.com/cms/open_data/v1/tempoLight"
_COULEURS = {"BLUE": "BLEU", "WHITE": "BLANC", "RED": "ROUGE"}


def lire_tempo(donnees: Mapping) -> dict[date, str]:
    """Jour → BLEU, BLANC ou ROUGE ; les clés « …-fallback » et les valeurs inconnues sont ignorées."""
    out: dict[date, str] = {}
    for cle, valeur in (donnees.get("values") or {}).items():
        try:
            jour = date.fromisoformat(cle)
        except (TypeError, ValueError):
            continue
        c = _COULEURS.get(str(valeur).strip().upper())
        if c:
            out[jour] = c
    return out


async def telecharger(url: str = URL_TEMPO) -> dict[date, str]:
    async with aiohttp.ClientSession(headers={"Accept": "application/json", "User-Agent": "linky-tic"}) as s, \
            s.get(url, timeout=aiohttp.ClientTimeout(total=30)) as r:
        r.raise_for_status()
        return lire_tempo(await r.json(content_type=None))
