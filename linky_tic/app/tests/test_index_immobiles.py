"""Les index rouges ne bougent pas pendant des semaines : les journées doivent quand même se terminer (carte Linky)."""

from datetime import UTC, date, datetime, timedelta

import pytest

from linky_tic.decoupage import prolonger
from linky_tic.format_carte import construire_attributs
from linky_tic.moteur import Donnees, calculer
from linky_tic.prix import Grille
from linky_tic.tarifs import INDEX_PAR_OPTION

T = INDEX_PAR_OPTION["TEMPO"]
DEBUT, GEL = datetime(2026, 12, 18, 23, tzinfo=UTC), datetime(2026, 12, 20, 18, 48, tzinfo=UTC)


def journees(fin, muets=("easf05", "easf06"), arret=None):
    """Relevés toutes les 30 min jusqu'à `fin` ; index `muets` sans relevé après GEL (dernier import de Home Assistant)."""
    index = {}
    for k, c in enumerate(T):
        l = [(DEBUT + timedelta(minutes=30 * i), 100.0 * k + (0.2 * i if c == "easf03" else 0))
             for i in range(int((fin - DEBUT) / timedelta(minutes=30)) + 1)]
        index[c] = [x for x in l if x[0] <= (GEL if c in muets else arret or fin)]
    return calculer(Donnees(index=index, correspondance=T, grille=Grille([]), couleurs={}), date(2026, 12, 19), date(2026, 12, 21)).jours


def test_la_veille_est_complete():
    jours = journees(datetime(2026, 12, 21, 22, 30, tzinfo=UTC))
    assert [jours[date(2026, 12, j)].complet for j in (19, 20, 21)] == [True, True, False]
    assert jours[date(2026, 12, 20)].total == pytest.approx(9.6)
    assert construire_attributs(jours, date(2026, 12, 21), prm="x")[1]["yesterdayDate"] == "2026-12-20"


def test_sans_aucun_releve_la_journee_reste_incomplete():
    jours = journees(datetime(2026, 12, 21, 22, 30, tzinfo=UTC), arret=GEL)  # ZLinky muet depuis le 20 à 19 h 48
    assert not jours[date(2026, 12, 20)].complet


def test_prolonger():
    a, b, c = (datetime(2026, 12, 20, h, tzinfo=UTC) for h in (1, 2, 3))
    assert prolonger({"x": [(a, 1.0)], "y": [(a, 5.0), (c, 7.0)], "z": []}) == {"x": [(a, 1.0), (c, 1.0)], "y": [(a, 5.0), (c, 7.0)], "z": []}
    assert prolonger({}) == {} and prolonger({"x": [(b, 2.0)]}) == {"x": [(b, 2.0)]}
