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


def test_periode_au_jour_exact_et_projection_an_dernier():
    j = jours_constants(date(2025, 10, 13), date(2026, 12, 7))
    p = bilan_periode(j, CONTRATS, date(2026, 10, 13), date(2026, 12, 8))
    mois = p["mois"]
    # Période du 13/10/2026 au 12/10/2027 : octobre 2026 à partir du 13, puis une dernière ligne du 1er au 12/10/2027
    assert len(mois) == 13 and p["fin"] == date(2027, 10, 12)
    assert mois[0]["mois"] == date(2026, 10, 1) and mois[0]["jours_mois"] == 19 and mois[0]["du"] == date(2026, 10, 13)
    assert mois[0]["kwh"] == 190 and mois[0]["abonnement"] == round(18.5 * 19 / 31, 2)
    assert mois[-1]["mois"] == date(2027, 10, 1) and mois[-1]["jours_mois"] == 12 and mois[-1]["au"] == date(2027, 10, 12)
    assert mois[-1]["mensualite"] is None  # la mensualité d'octobre est comptée sur la première ligne
    # octobre (19 jours) : 38 + 11,34 ; novembre : 60 + 18,5 ; décembre (en cours) : 62 + 18,5
    assert [m["total"] for m in mois[:3]] == [49.34, 78.5, 80.5]
    assert p["paye"] == 270 and p["solde"] == pytest.approx(90 - 49.34 + 11.5 + 9.5)
    # Mois à venir au coût du même mois un an avant (2 €/jour + 18 € d'abonnement en 2026), mensualité 90 €
    assert mois[3]["projection"] == 80 and mois[3]["projection_source"] == "an_dernier"  # janvier
    assert mois[4]["projection"] == 74  # février : 28 jours
    assert mois[-1]["projection"] == round(24 + 18.5 * 12 / 31, 2)  # 1er au 12/10/2026
    a_venir = (90 * 9) - (2 * 273 + 9 * 18)
    assert p["projection_fin"] == pytest.approx(p["solde"] + a_venir - mois[-1]["projection"], abs=0.01)
    assert p["projection_source"] == "an_dernier"


def test_periode_civile_sans_annee_precedente():
    j = jours_constants(date(2026, 1, 1), date(2026, 3, 9))
    p = bilan_periode(j, CONTRATS, date(2026, 1, 1), date(2026, 3, 10))
    mois = p["mois"]
    assert len(mois) == 12 and mois[0]["du"] is None and mois[0]["jours_mois"] == 31
    # Pas de données un an avant : coût moyen par jour des mois connus (janvier, février, mars en cours)
    connus = mois[:3]
    par_jour = sum(m["total"] for m in connus) / sum(m["jours_mois"] for m in connus)
    assert mois[3]["projection_source"] == "moyenne" and mois[3]["projection"] == round(par_jour * 30, 2)
    assert p["projection_source"] == "moyenne"
    attendu = p["solde"] + sum(m["mensualite"] - m["projection"] for m in mois[3:])  # 80 €, puis 90 € dès octobre
    assert p["projection_fin"] == pytest.approx(attendu, abs=0.01)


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


def test_arrivee_dans_le_logement():
    """Arrivée le 28/01 : rien n'est compté ni estimé avant, au lieu d'un mois de janvier extrapolé."""
    arrivee = date(2026, 1, 28)
    j = jours_constants(arrivee, date(2026, 12, 20), cout=4.0)
    contrats = [Contrat(date(2025, 1, 1), 120.0, 20.0)]
    p = bilan_periode(j, contrats, date(2025, 12, 22), date(2026, 12, 21), arrivee=arrivee)
    dec, jan, fev = p["mois"][:3]
    assert dec["avant_arrivee"] and dec["total"] is None and dec["mensualite"] is None and dec["abonnement"] == 0
    assert jan["du"] == arrivee and jan["jours_mois"] == 4 and not jan["estime"]
    assert jan["cout"] == 16 and jan["abonnement"] == round(20 * 4 / 31, 2) and jan["total"] == 18.58
    assert fev == bilan_mois(j, contrats, date(2026, 2, 1), date(2026, 12, 21)) | {"solde": fev["solde"]}
    assert p["paye"] == 11 * 120
    # Sans la date : l'ancien calcul, inchangé
    assert bilan_periode(j, contrats, date(2025, 12, 22), date(2026, 12, 21))["mois"][1]["total"] == 144


def test_arrivee_la_projection_ignore_l_ancien_logement():
    arrivee = date(2026, 1, 28)
    j = jours_constants(date(2025, 1, 1), date(2026, 3, 9), cout=4.0)
    p = bilan_periode(j, CONTRATS, date(2026, 1, 1), date(2026, 3, 10), arrivee=arrivee)
    assert {m["projection_source"] for m in p["mois"] if m["a_venir"]} == {"moyenne"}
    assert p["mois"][0]["kwh"] == 40


def test_les_derniers_jours_de_la_periode_sont_deduits_du_solde():
    """Période du 22/12 : le coût du 1er au 21/12 suivant compte dans le solde, terminée ou en cours."""
    j = jours_constants(date(2025, 12, 22), date(2026, 12, 26), cout=4.0)
    contrats = [Contrat(date(2025, 1, 1), 120.0, 20.0)]
    for auj in (date(2026, 12, 27), date(2026, 12, 10)):
        p = bilan_periode(j, contrats, date(2025, 12, 22), auj)
        assert p["mois"][-1]["total"] and p["solde"] == p["mois"][-1]["solde"] == p["projection_fin"]
        assert p["solde"] == pytest.approx(p["paye"] - p["cout"], abs=0.01)
    # Arrivée fin janvier, première mensualité en février : les jours de janvier sont dus aussi
    arrivee = date(2026, 1, 28)
    p = bilan_periode(j, [Contrat(date(2026, 2, 1), 100.0, 20.0)], date(2025, 12, 22), date(2026, 12, 27), arrivee=arrivee)
    assert p["paye"] == 1000 and p["mois"][1]["total"] and p["mois"][1]["mensualite"] is None
    assert p["solde"] == p["projection_fin"] == pytest.approx(p["paye"] - p["cout"], abs=0.01)
    # Sans date d'arrivée, un mois sans mensualité connue reste hors du solde
    p = bilan_periode(j, [Contrat(date(2026, 2, 1), 100.0, 20.0)], date(2025, 12, 22), date(2026, 12, 27))
    assert p["mois"][1]["solde"] == 0 and p["solde"] > p["paye"] - p["cout"]
    # Sans mensualité saisie : pas de solde
    assert bilan_periode(j, [], date(2025, 12, 22), date(2026, 12, 27))["solde"] == 0
