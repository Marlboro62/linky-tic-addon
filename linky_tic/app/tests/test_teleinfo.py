"""Eco-Devices : tarif, couleurs, option et puissance souscrite lus dans les attributs de l'entité de puissance."""

import asyncio
from datetime import UTC, date, datetime, timedelta

import pytest

from linky_tic import service as svc
from linky_tic import teleinfo as ti
from linky_tic.config import Config

from .test_service import FausseBase, FauxHA

# Attributs de l'intégration ecodevices (valeurs de l'issue 3)
ATTRIBUTS = {"unit_of_measurement": "VA", "type_heures": "HPJB", "type_heures_demain": "----", "option_tarifaire": "BBR*",
             "souscription": "45", "intensite_max": "90", "intensite_max_ph1": "90", "intensite_max_ph2": "0",
             "intensite_max_ph3": "0"}
E = "sensor.teleinfo_1"
MIDI = datetime(2026, 12, 19, 11, 0, tzinfo=UTC)


def etat(instant, va="1040", **a):
    return {"entity_id": E, "state": va, "attributes": {**ATTRIBUTS, **a}, "last_changed": (instant - timedelta(hours=3)).isoformat(),
            "last_updated": instant.isoformat()}


class EcoDevices(FauxHA):
    initial: dict | None = None

    async def etats(self):
        return [self.initial]


def creer(monkeypatch, initial=None, **options):
    cfg = Config(**options)
    cfg.entites = {**{k: "" for k in cfg.entites}, "sinsts": E}
    ha = EcoDevices()
    ha.initial = initial or etat(MIDI)
    horloge = [MIDI]
    monkeypatch.setattr(svc, "maintenant", lambda: horloge[0])
    s = svc.Service(cfg, FausseBase(), ha)

    async def recevoir(instant, **a):
        horloge[0] = instant
        await s.sur_changement({"data": {"entity_id": E, "new_state": etat(instant, **a), "old_state": etat(instant)}})

    return s, recevoir


@pytest.mark.parametrize("ptec, optarif, ltarf, ngtf", [
    ("HPJB", "BBR*", "HP BLEU", "TEMPO"), ("HCJW", "BBR(", "HC BLANC", "TEMPO"), ("HPJR", "BBR*", "HP ROUGE", "TEMPO"),
    ("HC..", "HC..", "HEURE CREUSE", "H PLEINE/CREUSE"), ("HP..", "HC..", "HEURE PLEINE", "H PLEINE/CREUSE"),
    ("TH..", "BASE", "BASE", "BASE"), ("HN..", "EJP.", None, None)])
def test_tarif(ptec, optarif, ltarf, ngtf):
    t = ti.lire({"type_heures": ptec, "option_tarifaire": optarif})
    assert (t.ltarf, t.ngtf) == (ltarf, ngtf)


@pytest.mark.parametrize("valeur, attendu", [("BLEU", "BLEU"), ("BLAN", "BLANC"), ("ROUG", "ROUGE"), ("----", None), (None, None)])
def test_demain(valeur, attendu):
    assert ti.lire({**ATTRIBUTS, "type_heures_demain": valeur}).demain == attendu


def test_puissance_souscrite():
    assert ti.lire(ATTRIBUTS).pref == 9
    assert ti.lire({**ATTRIBUTS, "souscription": "20", "intensite_max_ph2": "15", "intensite_max_ph3": "12"}).pref == 12
    assert ti.lire({**ATTRIBUTS, "souscription": None}).pref is None


@pytest.mark.parametrize("attributs", [None, {}, {"unit_of_measurement": "VA", "friendly_name": "SINSTS"}])
def test_pas_un_eco_devices(attributs):
    assert ti.lire(attributs) is None


def test_etats_initiaux(monkeypatch):
    s, _ = creer(monkeypatch)
    asyncio.run(s.lire_etats_initiaux())
    r = s.resume_instantane()
    assert r["tarif_en_cours"] == {"couleur": "BLEU", "tarif": "HP"} and r["couleur_jour"] == "BLEU"
    assert r["ngtf"] == "TEMPO" and r["option"] == "TEMPO" and r["puissance_souscrite_kva"] == 9
    assert r["couleur_demain"] is None
    assert s.base.c[date(2026, 12, 19)] == ("BLEU", "ltarf")


def test_puissance_des_options_prioritaire(monkeypatch):
    s, _ = creer(monkeypatch, puissance_souscrite_kva=12)
    asyncio.run(s.lire_etats_initiaux())
    assert s.puissance_kva == 12


def test_une_journee(monkeypatch):
    """Demain annoncé à 20 h, gardé après minuit, effacé à 6 h ; nouvelle couleur notée après le changement de jour."""
    s, recevoir = creer(monkeypatch)
    soir = datetime(2026, 12, 19, 19, 10, tzinfo=UTC)

    async def scenario():
        await s.lire_etats_initiaux()
        await recevoir(soir, type_heures_demain="ROUG")
        assert s.resume_instantane()["couleur_demain"] == "ROUGE"
        assert s.resume_instantane()["couleur_demain_source"] == "compteur"
        await recevoir(soir + timedelta(hours=6), type_heures="HCJB", type_heures_demain="ROUG")  # 2 h 10
        r = s.resume_instantane()
        assert r["couleur_demain"] == "ROUGE" and r["tarif_en_cours"] == {"couleur": "BLEU", "tarif": "HC"}
        for h, m in ((5, 1), (5, 5)):  # 6 h 01 et 6 h 05 : la couleur n'est pas encore sûre
            await recevoir(datetime(2026, 12, 20, h, m, tzinfo=UTC), type_heures="HPJR")
        assert s.resume_instantane()["couleur_jour"] == "ROUGE" and s.resume_instantane()["couleur_demain"] is None
        assert date(2026, 12, 20) not in s.base.c
        await recevoir(datetime(2026, 12, 20, 5, 11, tzinfo=UTC), type_heures="HPJR")
        assert s.base.c[date(2026, 12, 20)] == ("ROUGE", "ltarf")
        n = len(s.base.t["ltarf"])
        await recevoir(datetime(2026, 12, 20, 5, 12, tzinfo=UTC), type_heures="HPJR")
        assert len(s.base.t["ltarf"]) == n  # rien de neuf : pas d'écriture à chaque lecture

    asyncio.run(scenario())
    assert s.base.c[date(2026, 12, 19)][0] == "BLEU"


def test_couleur_de_rte_si_le_compteur_ne_la_donne_pas(monkeypatch):
    """Puissance lue sur un autre appareil (Shelly…) : ni tarif ni couleur dans ses attributs (issue 5)."""
    s, _ = creer(monkeypatch)
    s.signaux = {"tempo": {"donnees": {"calendrier": {"2026-12-19": "BLANC", "2026-12-20": "BLEU"}}}}
    assert s.resume_instantane()["couleur_jour"] == "BLANC"
    monkeypatch.setattr(svc, "maintenant", lambda: datetime(2026, 12, 20, 3, 0, tzinfo=UTC))  # 4 h : encore le jour Tempo du 19
    assert s.resume_instantane()["couleur_jour"] == "BLANC"
    s.instantane["ltarf"] = {"etat": "HC BLEU"}  # le compteur l'emporte
    assert s.resume_instantane()["couleur_jour"] == "BLEU"
    s.instantane["ltarf"] = {"etat": "TEMPO BLANC"}  # libellé sans HC ni HP : couleur de RTE, pas de tarif
    assert s.resume_instantane()["couleur_jour"] == "BLANC" and s.resume_instantane()["tarif_en_cours"] is None
    s.cfg.option_tarifaire, s.instantane = "BASE", {}
    assert s.resume_instantane()["couleur_jour"] is None


def test_coupure(monkeypatch):
    """Eco-Devices injoignable : l'entité perd ses attributs, puis les valeurs reprennent."""
    s, recevoir = creer(monkeypatch)

    async def scenario():
        await s.lire_etats_initiaux()
        await s.sur_changement({"data": {"entity_id": E, "new_state": {"state": "unavailable", "attributes": {},
                                "last_changed": (MIDI + timedelta(hours=1)).isoformat()}}})
        assert not s.tic_en_ligne()
        await recevoir(MIDI + timedelta(hours=11), type_heures="HCJB")
        assert s.resume_instantane()["ltarf"] == "HC BLEU"

    asyncio.run(scenario())


def test_entite_dediee_prioritaire(monkeypatch):
    s, recevoir = creer(monkeypatch)
    s.cfg.entites["ltarf"] = "sensor.lixee_current_price"
    s._grandeur_de = s.cfg.grandeur_de()

    async def scenario():
        await s.lire_etats_initiaux()
        assert s.instantane["ltarf"]["etat"] == "HP BLEU"
        await s.sur_changement({"data": {"entity_id": "sensor.lixee_current_price", "old_state": {"state": "HC BLANC"},
                                "new_state": {"state": "HP BLANC", "last_changed": MIDI.isoformat()}}})
        await recevoir(MIDI + timedelta(minutes=1))
        assert s.instantane["ltarf"]["etat"] == "HP BLANC"

    asyncio.run(scenario())
