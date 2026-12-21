"""La journée en cours avance à chaque relevé, pas par heures entières (carte Linky, capteur _today, MQTT)."""

from datetime import date, datetime, timedelta

import pytest

from linky_tic.moteur import Donnees, calculer
from linky_tic.prix import Grille, LignePrix
from linky_tic.tarifs import INDEX_PAR_OPTION, PARIS

T, J = INDEX_PAR_OPTION["TEMPO"], date(2026, 12, 22)
GRILLE = Grille([LignePrix(date(2026, 1, 1), c, t, 0.1 if t == "HC" else 0.2) for c in ("BLEU", "BLANC", "ROUGE") for t in ("HC", "HP")])


def paris(h, m=0, jour=22):
    return datetime(2026, 12, jour, h, m, tzinfo=PARIS)


def calcul(dernier, grille=GRILLE, actif="easf03"):
    """1,2 kWh par heure (0,1 toutes les 5 min) sur un seul index depuis la veille à midi."""
    t0 = paris(12, 0, 21)
    n = int((dernier - t0) / timedelta(minutes=5))
    index = {c: [(t0 + timedelta(minutes=5 * i), 100 + (0.1 * i if c == actif else 0)) for i in range(n + 1)] for c in T}
    return calculer(Donnees(index=index, correspondance=T, grille=grille, couleurs={}), date(2026, 12, 21), J)


@pytest.mark.parametrize("h, m, kwh", [(0, 5, 0.1), (0, 40, 0.8), (1, 0, 1.2), (3, 25, 4.1)])
def test_avance_toutes_les_5_minutes(h, m, kwh):
    r = calcul(paris(h, m))
    j = r.jours[J]
    assert j.total == j.hc == pytest.approx(kwh) and j.hp == 0 and j.cout == pytest.approx(kwh * 0.1)
    assert j.detail["BLANC"]["HC"] == pytest.approx(kwh) and not j.complet
    veille = r.jours[date(2026, 12, 21)]
    assert veille.total == pytest.approx(14.4) and veille.cout == pytest.approx(1.44)


def test_les_heures_restent_entieres():
    """Statistiques Énergie, exports : une heure entamée n'y est pas envoyée."""
    heures = calcul(paris(3, 25)).horaires
    dernieres = sorted(h.debut for h in heures if h.debut >= paris(0))
    assert [h.astimezone(PARIS).hour for h in dernieres] == [0, 1, 2]


def test_avant_le_premier_releve_du_jour():
    assert calcul(paris(23, 55, 21)).jours[J].total is None


def test_prix_inconnu():
    j = calcul(paris(0, 40), Grille([])).jours[J]
    assert j.total == pytest.approx(0.8) and j.cout is None


def test_jour_termine_inchange():
    """Recalcul d'une ancienne journée : la suite des relevés ne s'y ajoute pas."""
    t0 = paris(0, 0, 20)
    index = {c: [(t0 + timedelta(minutes=5 * i), 100 + (0.1 * i if c == "easf03" else 0)) for i in range(12 * 60)] for c in T}
    r = calculer(Donnees(index=index, correspondance=T, grille=GRILLE, couleurs={}), date(2026, 12, 20), date(2026, 12, 20))
    j = r.jours[date(2026, 12, 20)]
    assert j.total == pytest.approx(28.8) and j.complet
