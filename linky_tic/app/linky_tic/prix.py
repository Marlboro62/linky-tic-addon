"""Grille de prix Tempo datée : chaque prix s'applique à partir de sa date de début."""

from __future__ import annotations

from bisect import bisect_right
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date

from .tarifs import COULEURS, TARIFS


@dataclass(frozen=True)
class LignePrix:
    debut: date
    couleur: str  # BLEU, BLANC, ROUGE
    tarif: str  # HC, HP
    prix: float  # €/kWh TTC


class Grille:
    def __init__(self, lignes: Iterable[LignePrix] = ()):
        self._par_cle: dict[tuple[str, str], list[LignePrix]] = {}
        for l in sorted(lignes, key=lambda x: x.debut):
            self._par_cle.setdefault((l.couleur, l.tarif), []).append(l)

    def prix(self, jour: date, couleur: str | None, tarif: str) -> float | None:
        """Prix en vigueur ce jour-là ; None avant la première date connue."""
        if couleur is None:
            return None
        lignes = self._par_cle.get((couleur, tarif))
        if not lignes:
            return None
        i = bisect_right([l.debut for l in lignes], jour)
        return lignes[i - 1].prix if i else None

    def vide(self) -> bool:
        return not self._par_cle

    def actuelle(self, jour: date) -> dict[str, dict[str, float | None]]:
        return {c: {t: self.prix(jour, c, t) for t in TARIFS} for c in COULEURS}
