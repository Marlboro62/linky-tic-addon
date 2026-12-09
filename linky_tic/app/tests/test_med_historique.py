from datetime import UTC, date, datetime, timedelta

import pytest

from linky_tic.historique import etats, etats_avec_restauration, fusionner, instant, releves_historique, releves_statistiques
from linky_tic.med_format import construire_attributs, evolution, meme_jour_an_dernier
from linky_tic.moteur import DemiHeure, Jour

from .outils import paris

ATTRIBUTS_CARTE = [
    "daily", "dailyweek", "dailyweek_HC", "dailyweek_HP", "dailyweek_MP", "dailyweek_MP_time",
    "dailyweek_MP_over", "dailyweek_Tempo", "dailyweek_cost", "dailyweek_costHC", "dailyweek_costHP",
    "yesterday", "yesterday_evolution", "current_week", "last_week", "current_month",
    "current_month_last_year", "last_month", "last_month_last_year", "monthly_evolution", "current_year",
    "current_year_last_year", "yearly_evolution", "peak_offpeak_percent", "subscribed_power", "curves",
]


def jours_test():
    jours = {}
    j = date(2025, 1, 1)
    while j <= date(2026, 12, 7):
        jours[j] = Jour(j, total=10.0, hc=4.0, hp=6.0, cout=2.0, cout_hc=0.6, cout_hp=1.4, couleur="BLEU", complet=True)
        j += timedelta(days=1)
    jours[date(2026, 12, 7)] = Jour(date(2026, 12, 7), total=20.0, hc=5.0, hp=15.0, cout=11.0, cout_hc=0.8,
                                    cout_hp=10.2, couleur="ROUGE", pmax_va=5230.0,
                                    pmax_heure=paris(2026, 12, 7, 19, 12), complet=True)
    jours[date(2026, 12, 3)] = Jour(date(2026, 12, 3))  # jour sans données
    # aujourd'hui, incomplet : ignoré
    jours[date(2026, 12, 8)] = Jour(date(2026, 12, 8), total=3.0, hc=3.0, hp=0.0)
    return jours


def lire_liste(v):
    """Lecture de la carte (MED.list) : '-1' → None."""
    raw = v if isinstance(v, list) else str(v).split(",")
    return [None if str(x).strip() in ("", "-1") else str(x) for x in raw]


def test_attributs_compatibles_carte():
    dh = [DemiHeure(paris(2026, 12, 7, 19).astimezone(UTC), 1.1, 2400.0, "HP", "ROUGE", 0.78)]
    etat, a = construire_attributs(jours_test(), date(2026, 12, 8), prm="12345678901234", nb_jours=14,
                                   puissance_souscrite_kva=6, demi_heures=dh, version="0.1.0")
    for k in ATTRIBUTS_CARTE:
        assert k in a, k
    assert etat == 20.0 == a["yesterday"]
    assert a["yesterday_evolution"] == 100.0
    dates = lire_liste(a["dailyweek"])
    assert len(dates) == 14 and dates[0] == "2026-12-07T00:00:00" and dates[-1] == "2026-11-24T00:00:00"
    assert a["daily"][0] == 20.0 and a["daily"][4] == -1  # le 3 décembre manque
    assert lire_liste(a["dailyweek_HC"])[4] is None
    assert lire_liste(a["dailyweek_Tempo"])[:2] == ["RED", "BLUE"]
    assert lire_liste(a["dailyweek_MP"])[0] == "5.23"
    assert lire_liste(a["dailyweek_MP_time"])[0] == "2026-12-07T19:12:00"
    assert lire_liste(a["dailyweek_MP_over"])[0] == "false"
    assert lire_liste(a["dailyweek_cost"])[0] == "11.0"
    assert a["subscribed_power"] == 6
    assert a["pdl"] == "12345678901234"
    # semaine du lundi 7 décembre : un seul jour
    assert a["current_week"] == 20.0
    assert a["last_week"] == 60.0  # 30/11 → 6/12, le 3 sans données
    # décembre 2026 : 1er au 7, le 3 vide → 5 × 10 + 20 ; même période 2025 : 7 × 10
    assert a["current_month"] == 70.0 and a["current_month_last_year"] == 70.0
    assert a["last_month"] == 300.0 and a["monthly_evolution"] == 0.0
    assert a["peak_offpeak_percent"] == pytest.approx(60.0, abs=0.2)
    courbe = a["curves"][0]
    assert courbe["date"] == "2026-12-07" and courbe["tempo"] == "RED"
    assert len(courbe["kw"]) == 48 and courbe["kw"][38] == 2.4 and courbe["eur"][38] == 0.78
    assert courbe["hc"][0] == 1 and courbe["hc"][12] == 0 and courbe["hc"][44] == 1


def test_evolution_et_29_fevrier():
    assert evolution(110, 100) == 10.0
    assert evolution(5, 0) == 0.0
    assert meme_jour_an_dernier(date(2028, 2, 29)) == date(2027, 2, 28)


def test_statistiques_ha_en_releves():
    # Format réel de recorder/statistics_during_period (millisecondes)
    lignes = [{"start": 1796079600000, "end": 1796083200000, "state": 14242.994, "sum": 1.0},
              {"start": 1796083200000, "end": 1796086800000, "state": "unavailable"}]
    r = releves_statistiques(lignes)
    assert r == [(datetime.fromtimestamp(1796083200, UTC), 14242.994)]


def test_historique_minimal_ha():
    entrees = [{"s": "318", "lu": 1796710000.5}, {"s": "unavailable", "lu": 1796710100},
               {"s": "320", "lu": 1796710200, "lc": 1796710150}]
    r = releves_historique(entrees)
    assert r == [(datetime.fromtimestamp(1796710000.5, UTC), 318.0), (datetime.fromtimestamp(1796710150, UTC), 320.0)]
    assert etats([{"state": "HP ROUGE", "last_changed": "2026-12-08T06:00:01+01:00"}])[0][1] == "HP ROUGE"
    assert instant("2026-12-08T05:00:01Z") == datetime(2026, 12, 8, 5, 0, 1, tzinfo=UTC)


def test_fusion_des_sources():
    t = datetime(2026, 12, 1, tzinfo=UTC)
    assert fusionner([(t, 1.0)], [(t, 1.5), (t + timedelta(hours=1), 2.0)]) == [(t, 1.5), (t + timedelta(hours=1), 2.0)]


def test_restauration_apres_unavailable():
    e = etats_avec_restauration([
        {"s": "833AD401", "lu": 1796710000},
        {"s": "unavailable", "lu": 1796710100},
        {"s": "unknown", "lu": 1796710102},
        {"s": "833AD401", "lu": 1796710103},
        {"s": "873AD401", "lu": 1796710200},
    ])
    assert [r for _, _, r in e] == [False, True, False]
