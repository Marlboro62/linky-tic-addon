"""Consommation par appareil : tarif, couleur et coût de chaque heure, faux sauts écartés, lecture dans Home Assistant."""

import asyncio
from datetime import UTC, date, datetime, time, timedelta

import pytest

from linky_tic import appareils as ap
from linky_tic.ha import ClientHA, ErreurHA
from linky_tic.ha import situation as ap_situation
from linky_tic.prix import Grille, LignePrix
from linky_tic.tarifs import PARIS

PRIX = {("BLEU", "HC"): 0.13, ("BLEU", "HP"): 0.16, ("BLANC", "HC"): 0.15, ("BLANC", "HP"): 0.19, ("ROUGE", "HC"): 0.16, ("ROUGE", "HP"): 0.73}
CATALOGUE = {"fournisseurs": [{"provider_name": "EDF", "offers": [
    {"offer_name": "Tarif Bleu", "offer_type": "BASE", "valid_from": "2026-08-01", "power_variants": [{"power_kva": 6, "base_price": 0.20}]},
    {"offer_name": "Tarif Bleu", "offer_type": "BASE", "valid_until": "2026-07-31", "power_variants": [{"power_kva": 6, "base_price": 0.10}]},
    {"offer_name": "Zen Fixe", "offer_type": "BASE", "power_variants": [{"power_kva": 6, "base_price": 9}]},
    {"offer_name": "Tarif Bleu", "offer_type": "HC_HP", "power_variants": [{"power_kva": 6, "hc_price": 0.15, "hp_price": 0.21}]},
    {"offer_name": "Tempo", "offer_type": "TEMPO", "power_variants": [
        {"power_kva": 6, "tempo_blue_hc": 0.13, "tempo_blue_hp": 0.16, "tempo_red_hc": 0.16, "tempo_red_hp": 0.73}]}]}]}
MARDI, MERCREDI = date(2026, 12, 8), date(2026, 12, 9)


def h(jour, heure):
    return datetime.combine(jour, time(heure), PARIS).astimezone(UTC)


def contexte(option="TEMPO", plages=((time(22), time(6)),), prix=PRIX, **k):
    grille = Grille(LignePrix(date(2026, 1, 1), c, t, p) for (c, t), p in prix.items())
    return ap.Contexte(option, {MARDI: "BLEU", MERCREDI: "ROUGE"}, list(plages), grille, CATALOGUE, **k)


def test_nuit_avant_un_jour_rouge_facturee_en_bleu():
    """La journée Tempo change à 6 h : la nuit de mardi à mercredi reste au tarif du mardi, bleu."""
    r = ap.par_jour(contexte(), [(h(MARDI, 22), 2.0), (h(MERCREDI, 1), 1.0), (h(MERCREDI, 12), 1.0)], MARDI, MERCREDI, MERCREDI)
    mardi, mercredi = r["jours"]
    assert mardi["detail"] == {"BLEU": {"HC": 2.0}} and mardi["complet"]
    assert mercredi["detail"] == {"BLEU": {"HC": 1.0}, "ROUGE": {"HP": 1.0}} and not mercredi["complet"]
    assert mercredi["couts"] == {"TEMPO": 0.86, "HC_HP": 0.36, "BASE": 0.4} and mercredi["cout"] == 0.86
    assert (r["total_kwh"], r["hc_kwh"], r["hp_kwh"]) == (4.0, 3.0, 1.0)
    assert r["couts"]["BASE"] == 0.8


def test_plage_a_la_demie_partage_l_heure():
    r = ap.par_heure(contexte("HC", [(time(1, 30), time(7, 30))]), [(h(MARDI, 1), 1.0)])[0]
    assert r["detail"] == {"BLEU": {"HP": 0.5, "HC": 0.5}} and r["cout"] == r["couts"]["HC_HP"] == round(0.5 * 0.13 + 0.5 * 0.16, 4)


def test_option_base_et_prix_du_jour():
    r = ap.par_heure(contexte("BASE"), [(h(MARDI, 23), 1.0)])[0]
    assert r["detail"] == {"BLEU": {"HP": 1.0}} and r["couts"]["BASE"] == 0.16 and r["couts"]["TEMPO"] == 0.13
    juillet = ap.par_heure(contexte(), [(h(date(2026, 7, 1), 12), 1.0)])[0]
    assert juillet["couts"]["BASE"] == 0.10  # tarif Bleu en vigueur ce jour-là


def test_prix_ou_couleur_inconnus_pas_de_total_partiel():
    r = ap.par_jour(contexte(), [(h(MARDI, 12), 1.0), (h(date(2026, 12, 10), 12), 1.0)], MARDI, date(2026, 12, 10), date(2026, 12, 11))
    assert r["total_kwh"] == 2.0 and r["couts"]["TEMPO"] is None and r["couts"]["BASE"] == 0.4


def test_faux_saut_ecarte():
    """Au retour d'une coupure, une prise peut renvoyer tout son total : plus que la maison, donc impossible."""
    ctx = contexte(maison={h(MARDI, 12): 1.0})
    r = ap.par_jour(ctx, [(h(MARDI, 12), 136.4), (h(MARDI, 13), 2.0), (h(MARDI, 14), 40.0), (h(MARDI, 15), -5.0)], MARDI, MARDI, MERCREDI)
    assert r["total_kwh"] == 2.0 and r["ecarte_kwh"] == 176.4
    assert ctx.plausible(h(MARDI, 12), 1.1)  # petit écart d'horloge admis
    trou = contexte(maison={h(MARDI, 12): 0.0})  # relevé du Linky manquant : l'appareil n'y est pour rien
    assert trou.plausible(h(MARDI, 12), 2.0) and not trou.plausible(h(MARDI, 12), 13.5)


def test_releve_du_linky_en_retard():
    """8 décembre 2026 : Linky presque à zéro à 10 h, rattrapé à 11 h ; la lessive de 10 h est bien réelle."""
    ctx = contexte(maison={h(MARDI, 9): 0.179, h(MARDI, 10): 0.047, h(MARDI, 11): 1.366})
    r = ap.par_jour(ctx, [(h(MARDI, 10), 0.348), (h(MARDI, 11), 6.34)], MARDI, MARDI, MERCREDI)
    assert r["total_kwh"] == 0.348 and r["ecarte_kwh"] == 6.3


def test_changement_d_heure():
    jour = date(2026, 10, 25)  # 25 heures
    debut = datetime.combine(jour, time(0), PARIS).astimezone(UTC)
    r = ap.par_jour(contexte(), [(debut + timedelta(hours=i), 1.0) for i in range(25)], jour, jour, MARDI)
    assert r["total_kwh"] == 25.0 and r["hc_kwh"] == 9.0


def test_nom_court():
    assert [ap.nom_court(n) for n in ("Cumulus Energy", "Prise lan Énergie", "Energy")] == ["Cumulus", "Prise lan", "Energy"]


class HA(ClientHA):
    def __init__(self, reponses):
        super().__init__("ws://x", "http://x", "j")
        self.reponses, self.appels = reponses, []

    async def commande(self, type_, delai=300, **d):
        self.appels.append((type_, d))
        r = self.reponses[type_]
        if isinstance(r, Exception):
            raise r
        return r


def test_lecture_dans_home_assistant():
    ha = HA({"energy/get_prefs": {"device_consumption": [{"stat_consumption": "sensor.a"}, {"stat_consumption": "sensor.b", "name": "Four", "included_in_stat": "sensor.a"}]},
             "get_states": [{"entity_id": "sensor.a", "attributes": {"friendly_name": "Disjoncteur"}}],
             "config/entity_registry/list_for_display": ErreurHA("refusé"),
             "recorder/statistics_during_period": {"sensor.a": [{"start": 1797000000000, "change": 1.5}, {"start": 1797003600000, "change": None}]}})
    lus = asyncio.run(ha.appareils())
    assert [(a["id"], a["nom"], a["compris_dans"], a["puissance"]) for a in lus] == [("sensor.a", "Disjoncteur", None, None), ("sensor.b", "Four", "sensor.a", None)]
    debut = datetime(2026, 11, 1, tzinfo=UTC)
    r = asyncio.run(ha.consommations(["sensor.a", "sensor.b"], debut, debut + timedelta(days=40)))
    lectures = [d for t, d in ha.appels if t.startswith("recorder")]
    assert len(lectures) == 2 and lectures[0]["end_time"] == lectures[1]["start_time"] and lectures[0]["units"] == {"energy": "kWh"}
    assert r["sensor.a"][0] == (datetime.fromtimestamp(1797000000, UTC), 1.5) and r["sensor.b"] == []


def test_tableau_energie_absent_ou_erreur():
    assert asyncio.run(HA({"energy/get_prefs": ErreurHA("{'code': 'not_found', 'message': 'No prefs'}")}).appareils()) == []
    with pytest.raises(ErreurHA):
        asyncio.run(HA({"energy/get_prefs": ErreurHA("Connexion perdue")}).appareils())


def etat(i, v, classe=None, unite=None):
    return {"entity_id": i, "state": v, "attributes": {"device_class": classe, "unit_of_measurement": unite}}


def test_situation_d_un_appareil():
    etats = {e["entity_id"]: e for e in (etat("sensor.led_energy", "0", "energy", "kWh"), etat("sensor.led_power", "0.004", "power", "kW"),
                                         etat("switch.led", "on"), etat("sensor.x_power", "unavailable", "power", "W"))}
    contenu = ["sensor.led_energy", "sensor.led_power", "switch.led"]
    assert ap_situation("sensor.led_energy", contenu, etats) == {"puissance": "sensor.led_power", "watts": 4.0, "allume": True, "joignable": True}
    multiprise = ap_situation("sensor.led_energy", [*contenu, "sensor.x_power"], etats)
    assert multiprise["puissance"] is None and multiprise["watts"] is None  # laquelle des deux ? on ne devine pas
    choisi = ap_situation("sensor.led_energy", contenu, etats, "sensor.x_power")
    assert choisi["puissance"] == "sensor.x_power" and choisi["watts"] is None
    assert ap_situation("sensor.led_energy", [], {"sensor.led_energy": etat("sensor.led_energy", "unavailable")})["joignable"] is False
    assert ap_situation("externe:compteur", [], etats)["joignable"] is None  # statistique sans entité


def test_puissance_lue_dans_home_assistant():
    ha = HA({"recorder/statistics_during_period": {"sensor.p": [{"start": 1797000000000, "mean": 5.1}, {"start": 1797003600000, "mean": None}]}})
    debut = datetime(2026, 12, 1, tzinfo=UTC)
    r = asyncio.run(ha.puissances(["sensor.p"], debut, debut + timedelta(days=1)))
    assert r == {"sensor.p": [(datetime.fromtimestamp(1797000000, UTC), 5.1)]}
    assert ha.appels[0][1]["types"] == ["mean"] and ha.appels[0][1]["units"] == {"power": "W"}


def test_compteur_immobile_et_estimation():
    assert ap.compteur_immobile([]) and ap.compteur_immobile([(h(MARDI, 1), 0.0), (h(MARDI, 2), -5.0)])
    assert not ap.compteur_immobile([(h(MARDI, 1), 0.01)])
    assert ap.energie([(h(MARDI, 20), 5.0), (h(MARDI, 21), 0.0)]) == [(h(MARDI, 20), 0.005)]


def test_part_hc_hp_de_chaque_contrat():
    """Tempo compte ses heures creuses de 22 h à 6 h ; le contrat HC/HP, celles du compteur."""
    ctx = contexte(plages=[(time(12), time(14))])
    r = ap.par_jour(ctx, [(h(MARDI, 12), 1.0), (h(MARDI, 23), 2.0)], MARDI, MARDI, MERCREDI)
    assert r["par_tarif"]["TEMPO"] == {"HC": {"kwh": 2.0, "cout": 0.26}, "HP": {"kwh": 1.0, "cout": 0.16}}
    assert r["par_tarif"]["HC_HP"] == {"HC": {"kwh": 1.0, "cout": 0.15}, "HP": {"kwh": 2.0, "cout": 0.42}}
    assert "BASE" not in r["par_tarif"] and "par_tarif" not in r["jours"][0]
    for offre, tarifs in r["par_tarif"].items():
        assert round(sum(v["cout"] for v in tarifs.values()), 4) == r["couts"][offre]


def test_dates_de_remise_a_zero():
    def minuit(*j):
        return datetime(*j, tzinfo=PARIS)
    oct26 = minuit(2026, 10, 13)
    assert ap.prochaine_remise(oct26, "13/10", None) == minuit(2027, 10, 13)
    assert ap.prochaine_remise(oct26, "13/10", date(2027, 1, 1)) == minuit(2027, 1, 1)
    assert ap.prochaine_remise(minuit(2027, 1, 1), "13/10", date(2027, 1, 1)) == minuit(2027, 10, 13)
    assert ap.prochaine_remise(oct26, None, None) is None
    assert ap.prochaine_remise(minuit(2027, 1, 1), "29/2", None) == minuit(2027, 2, 28)
    assert ap.lire_annuel(" 13/10 ") == "13/10" and ap.lire_annuel("") is None
    for faux in ("31/2", "13", "10-13", "0/1"):
        with pytest.raises(ValueError):
            ap.lire_annuel(faux)
