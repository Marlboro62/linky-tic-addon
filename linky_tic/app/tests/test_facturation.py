"""Détail estimé de la facture : on retrouve exactement la capture de MyElectricalData (8/12/2026)."""

from datetime import date, timedelta

import pytest

from linky_tic.facturation import TAUX_DEFAUT, Taux, detail, taux_du


def test_chiffres_de_la_capture_myelectricaldata():
    # Capture MED : 4 111 kWh, accise 3,085 c€ HT → 126,82 € ; énergie HT 474,76 € ; abonnement HT 158,00 € (TTC 189,60 €) ;
    # TVA 120,32 € + 31,60 € ; total 911,50 €. Une période de 31 jours suffit à reproduire ces montants.
    conso_ttc = (474.76 + 126.82) * 1.2
    jours = [{"jour": date(2026, 1, 1) + timedelta(days=i), "total_kwh": 4111 / 31, "cout": conso_ttc / 31} for i in range(31)]
    d = detail(jours, lambda j: 189.60, [Taux(date(2000, 1, 1), 3.085, 20, 20)])
    m = {l["cle"]: l["montant"] for l in d["lignes"]}
    assert m["accise"] == pytest.approx(126.82, abs=0.01)
    assert m["energie"] == pytest.approx(474.76, abs=0.01)
    assert m["abonnement"] == pytest.approx(158.00, abs=0.01)
    assert m["tva"] == pytest.approx(151.92, abs=0.01)
    assert d["total_ttc"] == pytest.approx(911.50, abs=0.01)
    assert d["taxes"] == pytest.approx(278.74, abs=0.01) and d["part_taxes"] == pytest.approx(30.6, abs=0.05)
    parts = {l["cle"]: l["part"] for l in d["lignes"]}
    assert parts == {"energie": 52.1, "accise": 13.9, "abonnement": 17.3, "tva": 16.7}
    assert "4111 kWh × 3.085 c€ HT en moyenne" in d["lignes"][1]["detail"]


def test_taux_dates_et_jours_sans_cout():
    taux = [Taux(date(2026, 8, 1), 3.062, 20, 20), Taux(date(2027, 2, 1), 3.2, 20, 20)]
    assert taux_du(taux, date(2026, 1, 1)).accise == 3.062  # avant la première date : la plus ancienne
    assert taux_du(taux, date(2027, 3, 1)).accise == 3.2
    assert taux_du([], date(2027, 3, 1)) == TAUX_DEFAUT
    jours = [{"jour": date(2027, 1, 31), "total_kwh": 10, "cout": 2.0}, {"jour": date(2027, 2, 1), "total_kwh": 10, "cout": 2.0},
             {"jour": date(2027, 2, 2), "total_kwh": 10, "cout": None}]
    d = detail(jours, lambda j: None, taux)
    assert d["jours"] == 2 and not d["abonnement_connu"]
    assert {l["cle"]: l["montant"] for l in d["lignes"]}["accise"] == pytest.approx(0.3062 + 0.32, abs=0.005)  # arrondi au centime
    assert detail([], lambda j: None, taux) is None


def test_prix_ht_de_facture_convertis_en_ttc():
    """Facture EDF Tempo 6 kVA d'octobre 2026 : prix HT et accise de chaque période, contre la grille TTC publiée."""
    from linky_tic.facturation import abonnement_ttc, kwh_ttc
    aout_2025 = Taux(date(2025, 8, 1), 2.998, 20, 20)
    aout_2026 = Taux(date(2026, 8, 1), 3.062, 20, 20)
    # Grille EDF Tempo TTC du 1er août 2025 : 0,1232 / 0,1494 / 0,1391 / 0,1730 / 0,1460 / 0,6468
    for ht, ttc in [(0.0727, 0.1232), (0.0945, 0.1494), (0.0859, 0.1391), (0.1142, 0.1730), (0.0917, 0.1460), (0.5090, 0.6468)]:
        assert kwh_ttc(ht, aout_2025) == pytest.approx(ttc, abs=6e-5)
    # 1er août 2026 : bleu 0,1356 / 0,1654
    assert kwh_ttc(0.0824, aout_2026) == pytest.approx(0.1356, abs=6e-5)
    assert kwh_ttc(0.1072, aout_2026) == pytest.approx(0.1654, abs=6e-5)
    # Abonnement 11,89 € HT/mois + CTA ≈ 1,28 € → 15,80 € TTC
    assert abonnement_ttc(11.89, 1.277, aout_2026) == pytest.approx(15.80, abs=0.01)
