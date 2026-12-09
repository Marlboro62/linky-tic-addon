from datetime import date, timedelta

import pytest

from linky_tic.mensuel import Contrat, ajouter_mois, bilan_mois, bilan_periode, contrat_du, statut


def jours_constants(debut: date, fin: date, cout: float = 2.0, kwh: float = 10.0, sauf=()):
    out = {}
    j = debut
    while j <= fin:
        if j not in sauf:
            out[j] = {"jour": j, "total_kwh": kwh, "hc_kwh": 4.0, "hp_kwh": 6.0, "cout": cout, "cout_hc": 0.6,
                      "cout_hp": cout - 0.6, "couleur": "BLEU"}
        j += timedelta(days=1)
    return out


CONTRATS = [Contrat(date(2025, 10, 1), 80.0, 18.0), Contrat(date(2026, 10, 1), 90.0, 18.5)]


def test_statut_seuils():
    assert statut(70, 80) == "economie"  # -12,5 %
    assert statut(78, 80) == "normal"
    assert statut(84, 80) == "normal"  # +5 % pile
    assert statut(85, 80) == "depassement"
    assert statut(80, None) is None and statut(None, 80) is None


def test_contrat_date():
    assert contrat_du(CONTRATS, date(2026, 9, 1)).mensualite == 80
    assert contrat_du(CONTRATS, date(2026, 10, 1)).mensualite == 90
    assert contrat_du(CONTRATS, date(2020, 1, 1)) is None
    assert ajouter_mois(date(2026, 11, 1), 3) == date(2027, 2, 1)


def test_mois_complet():
    j = jours_constants(date(2026, 11, 1), date(2026, 11, 30))
    m = bilan_mois(j, CONTRATS, date(2026, 11, 1), date(2026, 12, 8))
    assert m["jours_donnees"] == 30 and not m["estime"]
    assert m["kwh"] == 300 and m["cout"] == 60.0
    assert m["total"] == 78.5  # 60 + abonnement 18,50
    assert m["ecart"] == 11.5 and m["statut"] == "economie"


def test_mois_incomplet_estime_au_prorata():
    j = jours_constants(date(2026, 11, 1), date(2026, 11, 30), cout=3.0, sauf={date(2026, 11, 1)})
    m = bilan_mois(j, CONTRATS, date(2026, 11, 1), date(2026, 12, 8))
    assert m["estime"] and m["jours_couts"] == 29
    assert m["cout"] == 87.0 and m["cout_estime"] == 90.0
    assert m["total"] == 108.5 and m["statut"] == "depassement"


def test_mois_en_cours_projete():
    j = jours_constants(date(2026, 12, 1), date(2026, 12, 7))
    m = bilan_mois(j, CONTRATS, date(2026, 12, 1), date(2026, 12, 8))
    assert m["en_cours"] and m["jours_donnees"] == 7
    assert m["cout_estime"] == 62.0  # 2 €/jour × 31 jours
    assert m["total"] == 80.5 and m["statut"] == "economie"  # 80,50 € projetés pour 90 € prélevés : -10,6 %


def test_periode_solde_et_projection():
    j = jours_constants(date(2025, 10, 13), date(2026, 12, 7))
    p = bilan_periode(j, CONTRATS, date(2026, 10, 13), date(2026, 12, 8))
    mois = p["mois"]
    assert mois[0]["mois"] == date(2026, 10, 1) and len(mois) == 12
    # octobre : 31 × 2 + 18,5 = 80,5 ; novembre : 60 + 18,5 = 78,5 ; décembre (en cours) : 62 + 18,5 = 80,5
    assert [m["total"] for m in mois[:3]] == [80.5, 78.5, 80.5]
    assert mois[0]["solde"] == 9.5 and mois[2]["solde"] == pytest.approx(9.5 + 11.5 + 9.5)
    assert mois[3]["a_venir"] and mois[3]["solde"] is None and mois[3]["mensualite"] == 90
    assert p["paye"] == 270 and p["solde"] == pytest.approx(30.5)
    moyen = (80.5 + 78.5 + 80.5) / 3
    assert p["projection_fin"] == pytest.approx(30.5 + 9 * (90 - moyen), abs=0.01)


def test_abonnement_de_l_offre_prioritaire():
    j = jours_constants(date(2026, 11, 1), date(2026, 11, 30))
    ab = [(date(2000, 1, 1), 15.5), (date(2026, 8, 1), 15.8)]
    m = bilan_mois(j, CONTRATS, date(2026, 11, 1), date(2026, 12, 8), ab)
    assert m["abonnement"] == 15.8 and m["abonnement_source"] == "grille"
    assert m["total"] == 75.8
    assert bilan_mois(j, CONTRATS, date(2026, 11, 1), date(2026, 12, 8))["abonnement_source"] == "saisi"


def test_abonnement_au_prorata_quand_il_change_en_cours_de_mois():
    j = jours_constants(date(2026, 10, 1), date(2026, 10, 31))
    ab = [(date(2025, 8, 1), 15.5), (date(2026, 10, 13), 15.8)]
    m = bilan_mois(j, CONTRATS, date(2026, 10, 1), date(2026, 12, 8), ab)
    assert m["abonnement"] == round((12 * 15.5 + 19 * 15.8) / 31, 2)
    # avant la première grille datée : l'abonnement saisi avec la mensualité
    ab = [(date(2026, 10, 16), 31.0)]
    m = bilan_mois(j, CONTRATS, date(2026, 10, 1), date(2026, 12, 8), ab)
    defaut = contrat_du(CONTRATS, date(2026, 10, 1)).abonnement
    assert m["abonnement"] == round((15 * defaut + 16 * 31.0) / 31, 2)
