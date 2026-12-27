from datetime import UTC, date, timedelta

import pytest

from linky_tic.decoupage import (
    DEMI_HEURE,
    agreger_jours,
    bornes_jour,
    couleur_depuis_conso,
    deltas,
    nettoyer,
    pmax_du_jour,
    points_ccasn,
    valeur_a,
)
from linky_tic.historique import releves_historique
from linky_tic.tarifs import INDEX_TEMPO_DEFAUT

from .outils import paris, simuler


def test_nettoyer_retire_zeros_baisses_et_doublons():
    t = paris(2026, 12, 1, 10)
    r = nettoyer([(t, 100.0), (t + timedelta(minutes=15), 0.0), (t + timedelta(minutes=30), 99.0),
                  (t + timedelta(minutes=45), 101.0), (t + timedelta(minutes=45), 101.5), (t - timedelta(hours=1), 98.0)])
    assert [v for _, v in r] == [98.0, 100.0, 101.5]


def test_valeur_a_interpole_entre_deux_releves():
    t = paris(2026, 12, 1, 23, 50)
    r = nettoyer([(t, 100.0), (t + timedelta(minutes=20), 102.0)])
    assert valeur_a(r, paris(2026, 12, 2, 0, 0)) == pytest.approx(101.0)
    assert valeur_a(r, t - timedelta(seconds=1)) is None
    assert valeur_a(r, t + timedelta(minutes=21)) is None  # après le dernier relevé


def test_valeur_a_sans_interpolation_sur_un_long_trou():
    t = paris(2026, 12, 1, 10)
    r = nettoyer([(t, 100.0), (t + timedelta(hours=5), 110.0)])
    assert valeur_a(r, t + timedelta(hours=1)) == 100.0


def test_deltas_horaires_conservent_le_total():
    t = paris(2026, 12, 1, 0, 7)
    r = nettoyer([(t + timedelta(minutes=15 * i), 100 + 0.25 * i) for i in range(4 * 24)])
    d = deltas(r, paris(2026, 12, 1), paris(2026, 12, 2))
    assert len(d) == 22  # la première heure (relevé à 0 h 07) et la dernière (fin à 23 h 52) manquent
    assert all(v == pytest.approx(1.0) for v in d.values())


def test_deltas_demi_heures():
    t = paris(2026, 12, 1, 0)
    r = nettoyer([(t + timedelta(minutes=15 * i), 100 + 0.25 * i) for i in range(9)])
    d = deltas(r, t, t + timedelta(hours=2), DEMI_HEURE)
    assert list(d.values()) == [0.5, 0.5, 0.5, 0.5]


def test_jour_de_changement_d_heure_a_23_heures():
    d0, d1 = bornes_jour(date(2026, 3, 29))
    assert d1 - d0 == timedelta(hours=23)
    idx = simuler(paris(2026, 3, 28, 22), paris(2026, 3, 30, 2), lambda j: "BLEU")
    horaires = {c: deltas(nettoyer(r), d0, d1) for c, r in idx.items()}
    j = agreger_jours(horaires)[date(2026, 3, 29)]
    assert j.heures == j.heures_attendues == 23
    assert j.complet
    assert sum(j.par_index.values()) == pytest.approx(23.0, abs=0.01)


def test_couleur_deduite_de_l_index_qui_monte():
    idx = simuler(paris(2026, 12, 7, 0), paris(2026, 12, 9, 7),
                  lambda j: {date(2026, 12, 6): "BLANC", date(2026, 12, 7): "ROUGE", date(2026, 12, 8): "BLEU", date(2026, 12, 9): "BLEU"}[j])
    h = {c: deltas(nettoyer(r), paris(2026, 12, 6), paris(2026, 12, 10)) for c, r in idx.items()}
    assert couleur_depuis_conso(h, INDEX_TEMPO_DEFAUT, date(2026, 12, 7)) == "ROUGE"
    assert couleur_depuis_conso(h, INDEX_TEMPO_DEFAUT, date(2026, 12, 8)) == "BLEU"
    assert couleur_depuis_conso(h, INDEX_TEMPO_DEFAUT, date(2026, 12, 20)) is None


def test_pmax_relevés_réels_smaxsn_1_figé():
    # Relevés réels du ZLinky, 6 → 8/12/2026 : SMAXSN-1 reste à 4160 VA (jamais republié, seulement restauré
    # après « unavailable »), alors que le maximum du 6 est 5790 VA. SMAXSN fait foi.
    smaxsn = releves_historique([
        {"s": "5500", "lc": "2026-12-06T23:18:32+01:00"},
        {"s": "5790", "lc": "2026-12-06T23:20:33+01:00"},
        {"s": "50", "lc": "2026-12-06T23:59:59.770049+01:00"},  # remise à zéro publiée juste avant minuit
        {"s": "330", "lc": "2026-12-07T00:00:59+01:00"},
        {"s": "2110", "lc": "2026-12-07T00:06:00+01:00"},
        {"s": "2210", "lc": "2026-12-07T01:07:22+01:00"},
        {"s": "2540", "lc": "2026-12-07T01:08:22.476124+01:00"},
        {"s": "unavailable", "lc": "2026-12-07T19:17:32+01:00"},
        {"s": "2540", "lc": "2026-12-07T19:17:34+01:00"},
        {"s": "110", "lc": "2026-12-08T00:00:03+01:00"},
        {"s": "570", "lc": "2026-12-08T00:08:05+01:00"},
    ])
    veille = releves_historique([
        {"s": "4160", "lc": "2026-12-06T22:00:00+01:00"},
        {"s": "unavailable", "lc": "2026-12-07T01:53:55+01:00"},
        {"s": "4160", "lc": "2026-12-07T01:53:57+01:00"},
        {"s": "4160", "lc": "2026-12-08T00:11:25+01:00"},
    ])
    assert pmax_du_jour(smaxsn, date(2026, 12, 6), veille) == (5790.0, paris(2026, 12, 6, 23, 20).replace(second=33))
    va, heure = pmax_du_jour(smaxsn, date(2026, 12, 7), veille)
    assert va == 2540.0
    assert heure.astimezone(paris(2026, 1, 1).tzinfo).strftime("%H:%M") == "01:08"
    assert pmax_du_jour(smaxsn, date(2026, 12, 8), veille)[0] == 570.0


def test_pmax_secours_smaxsn_1_seulement_s_il_change():
    veille = [(paris(2026, 12, 7, 23, 0), 4160.0), (paris(2026, 12, 8, 0, 5), 5230.0)]
    assert pmax_du_jour([], date(2026, 12, 7), veille) == (5230.0, None)
    fige = [(paris(2026, 12, 7, 23, 0), 4160.0), (paris(2026, 12, 8, 0, 5), 4160.0)]
    assert pmax_du_jour([], date(2026, 12, 7), fige) is None
    assert pmax_du_jour([], date(2026, 12, 9)) is None


def test_points_ccasn_relevés_réels():
    # Extrait réel du 8/12/2026 (heure de Paris)
    hist = [
        {"state": "356", "last_changed": "2026-12-08T04:00:00+01:00"},
        {"state": "338", "last_changed": "2026-12-08T04:30:05.106704+01:00"},
        {"state": "314", "last_changed": "2026-12-08T07:29:57.249552+01:00"},
        {"state": "286", "last_changed": "2026-12-08T07:59:59.691907+01:00"},
    ]
    p = points_ccasn(releves_historique(hist))
    def u(h, m):
        return paris(2026, 12, 8, h, m).astimezone(UTC)
    assert p == {u(3, 30): 356.0, u(4, 0): 338.0, u(7, 0): 314.0, u(7, 30): 286.0}


def test_pmax_ignore_le_zero_d_un_zlinky_juste_installe():
    zero = (paris(2026, 12, 26, 18, 46), 0.0)
    assert pmax_du_jour([zero], date(2026, 12, 26)) is None
    assert pmax_du_jour([zero, (paris(2026, 12, 26, 20, 0), 4200.0)], date(2026, 12, 26)) == (4200.0, paris(2026, 12, 26, 20, 0))
