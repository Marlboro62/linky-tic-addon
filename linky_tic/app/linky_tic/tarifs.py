"""Couleurs Tempo, tarifs HC/HP et correspondance des index EASF.

Couleurs : « BLEU », « BLANC », « ROUGE » dans tout l'add-on ; la carte content-card-linky-new et le catalogue
des offres (champs tempo_blue_hc…) emploient « BLUE », « WHITE », « RED ».
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

PARIS = ZoneInfo("Europe/Paris")

COULEURS = ("BLEU", "BLANC", "ROUGE")
TARIFS = ("HC", "HP")
COULEUR_EN = {"BLEU": "BLUE", "BLANC": "WHITE", "ROUGE": "RED"}
COULEUR_DEPUIS_EN = {v: k for k, v in COULEUR_EN.items()}

# Contrat Tempo : ordre des index fournisseur EASF01 à EASF06
INDEX_TEMPO_DEFAUT: dict[str, tuple[str, str]] = {
    "easf01": ("BLEU", "HC"),
    "easf02": ("BLEU", "HP"),
    "easf03": ("BLANC", "HC"),
    "easf04": ("BLANC", "HP"),
    "easf05": ("ROUGE", "HC"),
    "easf06": ("ROUGE", "HP"),
}

# Option tarifaire du compteur (NGTF) : Tempo (6 index), heures creuses (2 index) ou base (1 index).
# Hors Tempo, il n'y a pas de couleur : tout est rangé sous une seule « couleur » (BLEU) en interne, les écrans
# affichent alors Base, HC ou HP, et une offre Base ou HC/HP remplit la grille de prix pour toutes les couleurs.
OPTIONS = ("TEMPO", "HC", "BASE")
INDEX_PAR_OPTION: dict[str, dict[str, tuple[str, str]]] = {
    "TEMPO": INDEX_TEMPO_DEFAUT,
    "HC": {"easf01": ("BLEU", "HC"), "easf02": ("BLEU", "HP")},
    "BASE": {"easf01": ("BLEU", "HP")},
}


def option_depuis_ngtf(ngtf: str | None) -> str | None:
    """NGTF du compteur (« TEMPO », « BASE », « H PLEINE/CREUSE »…) → option ; None si inconnue."""
    s = " ".join(str(ngtf or "").upper().split())
    if not s or s in ("UNKNOWN", "UNAVAILABLE", "NONE"):
        return None
    if "TEMPO" in s or "BBR" in s:
        return "TEMPO"
    if "BASE" in s:
        return "BASE"
    if "CREUSE" in s or "PLEINE" in s or "HC" in s or "HP" in s:
        return "HC"
    return None


def pres_du_changement_de_jour(instant: datetime, marge_minutes: int = 10) -> bool:
    """Instant à moins de `marge_minutes` de 6 h (heure de Paris) : l'horloge du compteur et celle de Home Assistant
    ne sont pas synchronisées, une valeur datée de 5 h 59 peut déjà donner la couleur du jour Tempo suivant."""
    local = instant.astimezone(PARIS)
    minutes = local.hour * 60 + local.minute - 6 * 60
    return -marge_minutes <= minutes < marge_minutes


# Le jour Tempo commence à 6 h (heure de Paris)
HEURE_DEBUT_JOUR_TEMPO = 6


@dataclass(frozen=True)
class IndexTarif:
    cle: str  # easf01 …
    couleur: str
    tarif: str


def normaliser_couleur(valeur: str | None) -> str | None:
    """« bleu », « BLUE », « Bleu » … → « BLEU » ; None si inconnue."""
    if not valeur:
        return None
    v = str(valeur).strip().upper()
    if v in COULEURS:
        return v
    if v in COULEUR_DEPUIS_EN:
        return COULEUR_DEPUIS_EN[v]
    return None


_LTARF = re.compile(r"\b(HC|HP)\b\s*[^A-Z]*\s*(BLEU|BLANC|ROUGE)|\b(BLEU|BLANC|ROUGE)\b\s*[^A-Z]*\s*\b(HC|HP)\b")
# Libellés de l'ancien mode historique : HCJB, HPJW, HPJR …
_PTEC = re.compile(r"^(HC|HP)J([BWR])$")


def lire_ltarf(ltarf: str | None) -> tuple[str, str] | None:
    """LTARF du mode standard (« HP ROUGE », « HC  BLEU ») → (couleur, tarif)."""
    if not ltarf:
        return None
    s = " ".join(str(ltarf).upper().split())
    m = _PTEC.match(s.replace(" ", ""))
    if m:
        return {"B": "BLEU", "W": "BLANC", "R": "ROUGE"}[m.group(2)], m.group(1)
    m = _LTARF.search(s)
    if not m:
        return None
    if m.group(1):
        return m.group(2), m.group(1)
    return m.group(3), m.group(4)


def jour_tempo(instant: datetime) -> date:
    """Jour Tempo d'un instant : de 6 h à 6 h, heure de Paris (à 4 h, c'est encore la veille)."""
    local = instant.astimezone(PARIS)
    return (local - timedelta(hours=HEURE_DEBUT_JOUR_TEMPO)).date()


def est_heure_creuse_tempo(instant: datetime) -> bool:
    """Heures creuses Tempo : de 22 h à 6 h."""
    h = instant.astimezone(PARIS).hour
    return h >= 22 or h < 6
