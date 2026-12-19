"""Décodage du registre de statuts STGE du Linky en mode standard (Enedis-NOI-CPT_54E, § 6.2.3.14).

Le ZLinky publie STGE en hexadécimal sur 8 caractères (32 bits), par exemple « 833AD401 ».
"""

from __future__ import annotations

from dataclasses import dataclass
from collections.abc import Mapping
from datetime import date, datetime, timedelta

from .tarifs import jour_tempo

_COULEUR = {0: None, 1: "BLEU", 2: "BLANC", 3: "ROUGE"}

_ORGANE_COUPURE = {
    0: "fermé",
    1: "ouvert sur surpuissance",
    2: "ouvert sur surtension",
    3: "ouvert sur délestage",
    4: "ouvert sur ordre CPL ou Euridis",
    5: "ouvert sur surchauffe avec I > Imax",
    6: "ouvert sur surchauffe avec I < Imax",
}


@dataclass(frozen=True)
class Stge:
    brut: int
    contact_sec_ouvert: bool
    organe_coupure: str
    cache_borne_ouvert: bool
    surtension: bool
    depassement_puissance: bool
    producteur: bool
    energie_negative: bool
    index_fournisseur: int  # 1 à 16 : EASF01 … EASF16
    index_distributeur: int  # 1 à 4 : EASD01 … EASD04
    horloge_degradee: bool
    mode_standard: bool
    couleur_jour: str | None
    couleur_demain: str | None
    preavis_pointe_mobile: int
    pointe_mobile: int


def _bits(v: int, debut: int, nb: int) -> int:
    return (v >> debut) & ((1 << nb) - 1)


def decoder_stge(valeur: str | int | None) -> Stge | None:
    """« 833AD401 » → Stge ; None si la valeur n'est pas un registre lisible."""
    if valeur is None:
        return None
    if isinstance(valeur, int):
        v = valeur
    else:
        s = str(valeur).strip().upper().removeprefix("0X")
        if not s or len(s) > 8:
            return None
        try:
            v = int(s, 16)
        except ValueError:
            return None
    return Stge(
        brut=v,
        contact_sec_ouvert=bool(_bits(v, 0, 1)),
        organe_coupure=_ORGANE_COUPURE.get(_bits(v, 1, 3), "inconnu"),
        cache_borne_ouvert=bool(_bits(v, 4, 1)),
        surtension=bool(_bits(v, 6, 1)),
        depassement_puissance=bool(_bits(v, 7, 1)),
        producteur=bool(_bits(v, 8, 1)),
        energie_negative=bool(_bits(v, 9, 1)),
        index_fournisseur=_bits(v, 10, 4) + 1,
        index_distributeur=_bits(v, 14, 2) + 1,
        horloge_degradee=bool(_bits(v, 16, 1)),
        mode_standard=bool(_bits(v, 17, 1)),
        couleur_jour=_COULEUR[_bits(v, 24, 2)],
        couleur_demain=_COULEUR[_bits(v, 26, 2)],
        preavis_pointe_mobile=_bits(v, 28, 2),
        pointe_mobile=_bits(v, 30, 2),
    )



def couleur_demain(stge: Stge | None, rte: Mapping[date, str], maintenant: datetime,
                   teleinfo: str | None = None) -> tuple[str | None, str | None]:
    """Couleur du prochain jour Tempo (celui qui commence au prochain 6 h) et sa source :
    « compteur » (STGE ou DEMAIN de la téléinfo, reçue d'Enedis vers 20 h) d'abord, sinon « rte » (annonce publiée vers 10 h 40)."""
    if stge and stge.couleur_demain:
        return stge.couleur_demain, "compteur"
    if teleinfo:
        return teleinfo, "compteur"
    c = rte.get(jour_tempo(maintenant) + timedelta(days=1))
    return (c, "rte") if c else (None, None)
