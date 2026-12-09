"""Fabrique de relevés synthétiques : un foyer qui consomme une puissance donnée, heure par heure."""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, date, datetime, time, timedelta

from linky_tic.decoupage import Releve
from linky_tic.tarifs import INDEX_TEMPO_DEFAUT, PARIS, est_heure_creuse_tempo, jour_tempo


def paris(a: int, m: int, j: int, h: int = 0, mi: int = 0) -> datetime:
    return datetime(a, m, j, h, mi, tzinfo=PARIS)


def simuler(
    debut: datetime,
    fin: datetime,
    couleur_du_jour: Callable[[date], str],
    puissance_w: Callable[[datetime], float] = lambda t: 1000.0,
    pas: timedelta = timedelta(minutes=15),
    depart: float = 1000.0,
    est_hc: Callable[[datetime], bool] = est_heure_creuse_tempo,
) -> dict[str, list[Releve]]:
    """Relevés des six index EASF tous les `pas`, d'après la couleur Tempo et la puissance consommée."""
    index = {cle: depart for cle in INDEX_TEMPO_DEFAUT}
    cle_de = {v: k for k, v in INDEX_TEMPO_DEFAUT.items()}
    out: dict[str, list[Releve]] = {cle: [] for cle in INDEX_TEMPO_DEFAUT}
    t = debut.astimezone(UTC)
    fin = fin.astimezone(UTC)
    # pas d'une minute pour l'intégration, relevé tous les `pas`
    minute = timedelta(minutes=1)
    prochain = t
    while t <= fin:
        if t >= prochain:
            for cle, v in index.items():
                out[cle].append((t, round(v, 3)))
            prochain = t + pas
        couleur = couleur_du_jour(jour_tempo(t))
        tarif = "HC" if est_hc(t) else "HP"
        index[cle_de[(couleur, tarif)]] += puissance_w(t) / 1000 / 60
        t += minute
    return out


def minuit(j: date) -> datetime:
    return datetime.combine(j, time(0), PARIS)
