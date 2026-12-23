"""Numéro de compteur (PRM) remplacé par un numéro factice dans les journaux, que l'on partage pour demander de l'aide.

Le numéro factice est tiré au hasard puis gardé en base : le même d'un démarrage à l'autre, sans lien avec le vrai.
"""

from __future__ import annotations

import logging
import re
import secrets
from typing import Any

DEBUT = "00000"  # aucun vrai PRM ne commence ainsi : le numéro factice se reconnaît


class Masque:
    def __init__(self) -> None:
        self.factice = f"{DEBUT}{secrets.randbelow(10**9):09d}"
        self._vrais: set[str] = set()

    async def charger(self, base: Any) -> None:
        garde = await base.lire_etat("prm_factice")
        if isinstance(garde, str) and re.fullmatch(DEBUT + r"\d{9}", garde):
            self.factice = garde
        else:
            await base.ecrire_etat("prm_factice", self.factice)

    def ajouter(self, prm: str | None) -> None:
        if prm and len(prm) >= 6 and prm != self.factice:  # trop court : ce n'est pas un PRM, et il masquerait tout
            self._vrais.add(prm)

    def __call__(self, texte: str) -> str:
        for prm in self._vrais:
            texte = texte.replace(prm, self.factice)
        return texte


class Formateur(logging.Formatter):
    """Masque la ligne entière, détail des erreurs compris."""

    def __init__(self, format_: str, masque: Masque):
        super().__init__(format_)
        self.masque = masque

    def format(self, record: logging.LogRecord) -> str:
        return self.masque(super().format(record))
