"""Comparatif des offres : ventilation de la consommation, prix par type d'offre, classement et écarts."""

import asyncio
from datetime import UTC, date, datetime, time, timedelta

import pytest

from linky_tic import comparatif as cmp
from linky_tic import service as svc
from linky_tic.config import Config
from linky_tic.tarifs import PARIS

from .test_service import FausseBase, FauxHA


def demi_heures(jour: date, couleur: str, w_par_heure: dict[int, float]):
    """Une journée : kWh par demi-heure selon l'heure locale."""
    t = datetime.combine(jour, time(0), PARIS)
    out = []
    for k in range(48):
        debut = (t + timedelta(minutes=30 * k)).astimezone(UTC)
        out.append({"debut": debut, "kwh": w_par_heure.get(debut.astimezone(PARIS).hour, 0.0) * 0.5 / 1000, "couleur": couleur})
    return out


def test_plages():
    p = cmp.lire_plages("22:00-06:00")
    assert cmp.dans_plages(time(23, 30), p) and cmp.dans_plages(time(5, 59), p) and not cmp.dans_plages(time(6, 0), p)
    p = cmp.lire_plages("01:30-07:30, 12h30-14h30")
    assert cmp.dans_plages(time(13, 0), p) and not cmp.dans_plages(time(8, 0), p)
    with pytest.raises(ValueError):
        cmp.lire_plages("n'importe quoi")


def test_prix_par_type():
    # mardi 13 janvier 2026, jour rouge : 2 kWh à 3 h (HC), 2 kWh à 10 h (HP)
    conso = cmp.ventiler(demi_heures(date(2026, 1, 13), "ROUGE", {3: 4000, 10: 4000}), cmp.lire_plages("22:00-06:00"))
    assert conso.kwh == pytest.approx(8.0) and conso.jours == 1
    tempo = {"tempo_blue_hc": .1, "tempo_blue_hp": .2, "tempo_white_hc": .3, "tempo_white_hp": .4, "tempo_red_hc": .5, "tempo_red_hp": .9}
    # à 3 h le 13, le jour Tempo est le 12 (couleur de la ligne : celle de son jour Tempo, ici ROUGE pour tout le test)
    assert cmp.chiffrer("TEMPO", tempo, conso)[0] == pytest.approx(4 * .5 + 4 * .9)
    assert cmp.chiffrer("BASE", {"base_price": .2}, conso)[0] == pytest.approx(1.6)
    assert cmp.chiffrer("HC_HP", {"hc_price": .15, "hp_price": .25}, conso)[0] == pytest.approx(4 * .15 + 4 * .25)
    # EJP : pointe de 7 h à 1 h les jours rouges
    assert cmp.chiffrer("EJP", {"ejp_normal": .2, "ejp_peak": .8}, conso)[0] == pytest.approx(4 * .2 + 4 * .8)
    saison = {"hc_price_summer": .1, "hp_price_summer": .15, "hc_price_winter": .2, "hp_price_winter": .3, "peak_day_price": .7}
    assert cmp.chiffrer("SEASONAL", saison, conso)[0] == pytest.approx(4 * .2 + 4 * .7)
    flex = {"flex_normal_hc": .1, "flex_normal_hp": .2, "flex_sobriete_hc": .3, "flex_sobriete_hp": .6, "flex_bonus_hc": 0, "flex_bonus_hp": 0}
    assert cmp.chiffrer("FLEX", flex, conso)[0] == pytest.approx(4 * .3 + 4 * .6)


def test_week_end():
    # samedi 17 janvier 2026 : 2 kWh à 3 h, 2 kWh à 10 h
    conso = cmp.ventiler(demi_heures(date(2026, 1, 17), "BLEU", {3: 4000, 10: 4000}), cmp.lire_plages("22:00-06:00"))
    v = {"hc_price": .15, "hp_price": .25, "hc_price_weekend": .1, "hp_price_weekend": .2}
    assert cmp.chiffrer("HC_WEEKEND", v, conso)[0] == pytest.approx(4 * .1 + 4 * .2)
    assert cmp.chiffrer("HC_NUIT_WEEKEND", v, conso)[0] == pytest.approx(8 * .1)  # tout le week-end en HC
    assert cmp.chiffrer("BASE_WEEKEND", {"base_price": .2, "base_price_weekend": .12}, conso)[0] == pytest.approx(8 * .12)


def test_classement_et_ecart_par_mensualite():
    conso = cmp.ventiler(sum((demi_heures(date(2026, 1, 1) + timedelta(days=k), "BLEU", {h: 500 for h in range(24)})
                              for k in range(30)), []), cmp.lire_plages("22:00-06:00"))
    tempo = {"tempo_blue_hc": .13, "tempo_blue_hp": .16, "tempo_white_hc": .15, "tempo_white_hp": .19, "tempo_red_hc": .16, "tempo_red_hp": .73}
    catalogue = {"fournisseurs": [
        {"provider_name": "EDF", "offers": [
            {"offer_name": "Tempo", "offer_type": "TEMPO", "valid_from": "2026-08-01", "power_variants": [{"power_kva": 6, "subscription_price": 15.8, **tempo}]},
            {"offer_name": "Tempo", "offer_type": "TEMPO", "valid_from": "2025-08-01", "valid_until": "2026-07-31",
             "power_variants": [{"power_kva": 6, "subscription_price": 1.0, **tempo}]},  # ancienne grille : ignorée
            {"offer_name": "Bleu Base", "offer_type": "BASE", "power_variants": [{"power_kva": 6, "subscription_price": 12.0, "base_price": .19}]}]},
        {"provider_name": "Autre", "offers": [
            {"offer_name": "Base 9", "offer_type": "BASE", "power_variants": [{"power_kva": 9, "subscription_price": 9.0, "base_price": .1}]}]},
    ]}
    offres = cmp.offres_en_vigueur(catalogue, date(2026, 12, 9))
    assert len(offres) == 3
    r = cmp.comparer(conso, offres, 6, {"fournisseur": "EDF", "offre": "Tempo", "type": "TEMPO"})
    assert [o["offre"] for o in r["offres"]] == ["Tempo", "Bleu Base"]  # pas de variante 6 kVA pour « Base 9 »
    act, base = r["offres"]
    assert act["actuel"] and r["rang_actuel"] == 1 and act["ecart"] == 0
    assert base["ecart"] == pytest.approx(base["total"] - act["total"], abs=0.01) and base["ecart"] > 0
    assert base["ecart_mois"] == pytest.approx(base["ecart"] / (30 / (365.25 / 12)), abs=0.01)
    assert r["periode"]["jours"] == 30 and r["periode"]["couverture"] == 1.0


def test_service_contrat_hors_catalogue(monkeypatch):
    monkeypatch.setattr(svc, "aujourd_hui", lambda: date(2026, 2, 1))

    async def scenario():
        base = FausseBase()
        base.prix = {(date(2000, 1, 1), c, t): p for c, t, p in [("BLEU", "HC", .1), ("BLEU", "HP", .2), ("BLANC", "HC", .3),
                                                                   ("BLANC", "HP", .4), ("ROUGE", "HC", .5), ("ROUGE", "HP", .9)]}
        base.ab = {date(2000, 1, 1): 15.0}
        lignes = sum((demi_heures(date(2026, 1, 1) + timedelta(days=k), "BLEU", {h: 400 for h in range(24)}) for k in range(31)), [])

        async def courbe(a, b):
            return [l for l in lignes if a <= l["debut"] < b]
        base.courbe = courbe
        s = svc.Service(Config(), base, FauxHA())
        s.puissance_kva = 6
        return await s.comparer_offres(plages="23:00-07:00")
    r = asyncio.run(scenario())
    assert r["actuel"]["fournisseur"] == "Mon contrat" and r["plages_hc"] == "23:00-07:00"
    assert r["periode"]["jours"] == 31 and len(r["offres"]) > 10  # catalogue livré, offres à 6 kVA
    assert [o["total"] for o in r["offres"]] == sorted(o["total"] for o in r["offres"])


def test_super_creuses_zen_estival():
    """Zen Estival : super creuses 11 h – 18 h l'été et 22 h – 7 h l'hiver, quelles que soient les plages HC du compteur."""
    v = {"hsc_price_summer": .1, "hc_price_summer": .14, "hp_price_summer": .16,
         "hsc_price_winter": .2, "hc_price_winter": .21, "hp_price_winter": .27}
    # 1 kWh dans chacune des heures 6, 7, 10, 11, 17, 18, 21, 22 : 2 la nuit, 2 en journée, 4 en heures pleines
    heures = {h: 1000 for h in (6, 7, 10, 11, 17, 18, 21, 22)}
    for plages in ("22:00-06:00", "01:30-07:30, 12:30-14:30"):
        ete = cmp.ventiler(demi_heures(date(2026, 4, 1), "BLEU", heures), cmp.lire_plages(plages))
        assert cmp.chiffrer("SUPER_HC", v, ete)[0] == pytest.approx(2 * .1 + 2 * .14 + 4 * .16)
        hiver = cmp.ventiler(demi_heures(date(2026, 11, 1), "BLEU", heures), cmp.lire_plages(plages))
        assert cmp.chiffrer("SUPER_HC", v, hiver)[0] == pytest.approx(2 * .2 + 2 * .21 + 4 * .27)


def test_horaires_fixes_de_l_option_flex():
    """Option Flex : pleines 8 h – 13 h et 18 h – 20 h, week-end compris, quelles que soient les plages HC du compteur."""
    v = {"flex_normal_hc": .1, "flex_normal_hp": .2, "flex_sobriete_hc": .3, "flex_sobriete_hp": .7, "flex_bonus_hc": .1, "flex_bonus_hp": .2}
    # 1 kWh dans chacune des heures 7, 8, 12, 13, 17, 18, 19, 20 : 4 en heures pleines, 4 en heures creuses
    heures = {h: 1000 for h in (7, 8, 12, 13, 17, 18, 19, 20)}
    for plages in ("22:00-06:00", "01:30-07:30, 12:30-14:30"):
        for jour in (date(2026, 1, 13), date(2026, 1, 17)):  # mardi, samedi
            normal = cmp.ventiler(demi_heures(jour, "BLEU", heures), cmp.lire_plages(plages))
            assert cmp.chiffrer("FLEX", v, normal)[0] == pytest.approx(4 * .1 + 4 * .2)
        sobriete = cmp.ventiler(demi_heures(date(2026, 1, 13), "ROUGE", heures), cmp.lire_plages(plages))
        assert cmp.chiffrer("FLEX", v, sobriete)[0] == pytest.approx(4 * .3 + 4 * .7)
