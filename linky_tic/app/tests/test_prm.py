"""PRM saisi à la main, et téléinfo d'un Eco-Devices (index Tempo en Wh, sans STGE, LTARF ni PRM)."""

import asyncio
import json
from datetime import date

import pytest

from linky_tic import configuration as conf
from linky_tic import service as svc
from linky_tic.config import Config, charger, lire_prm

from .test_service import FIN_DE_JOUR, FausseBase, FauxHA, statistiques_ha

PRM = "09876543210987"
ENTITES = {f"easf0{i}": f"sensor.teleinfo_1_{n}_total" for i, n in enumerate(
    ("jour_bleu_hc", "jour_bleu_hp", "jour_blanc_hc", "jour_blanc_hp", "jour_rouge_hc", "jour_rouge_hp"), 1)}


@pytest.mark.parametrize("saisie, attendu", [(PRM, PRM), ("09 876 543 210 987", PRM), ("", ""), (None, "")])
def test_lecture(saisie, attendu):
    assert lire_prm(saisie) == attendu


@pytest.mark.parametrize("saisie", ["1234", PRM + "1", "sensor.lixee_site_id"])
def test_prm_invalide(saisie, tmp_path):
    with pytest.raises(ValueError, match="14 chiffres"):
        lire_prm(saisie)
    p = tmp_path / "options.json"
    p.write_text(json.dumps({"prm": saisie}), encoding="utf-8")
    assert charger(str(p)).prm == ""  # l'add-on démarre quand même


def test_assistant(tmp_path):
    p = tmp_path / "options.json"
    v = conf.valider({"source": "mqtt", "zlinky_mqtt_hote": "nas", "prm": PRM}, {})
    conf.enregistrer(str(p), v)
    assert charger(str(p)).prm == PRM and conf.public(conf.lire(str(p)))["prm"] == PRM


class EcoDevices(FauxHA):
    async def etats(self):
        return [{"entity_id": e, "state": str(statistiques_ha(FIN_DE_JOUR[g])[-1]["state"] * 1000),
                 "attributes": {"unit_of_measurement": "Wh"}} for g, e in ENTITES.items()]

    async def statistiques(self, ids, a, b, periode):
        return {ENTITES[g]: [l for l in statistiques_ha(v) if a.timestamp() * 1000 <= l["start"] < b.timestamp() * 1000]
                for g, v in FIN_DE_JOUR.items() if ENTITES.get(g) in ids}

    async def historique(self, ids, a, b):
        return {}


@pytest.mark.parametrize("prm, capteurs", [("", []), (PRM, [f"sensor.tic_linky_{PRM}_today", f"sensor.tic_linky_{PRM}_consumption"])])
def test_eco_devices(monkeypatch, prm, capteurs):
    monkeypatch.setattr(svc, "aujourd_hui", lambda: date(2026, 12, 8))
    cfg = Config(prm=prm, option_tarifaire="TEMPO", puissance_souscrite_kva=9)
    cfg.entites = {**{k: "" for k in cfg.entites}, **ENTITES}
    s = svc.Service(cfg, FausseBase(), EcoDevices())

    async def scenario():
        await s.demarrer()
        await s.publier()

    asyncio.run(scenario())
    assert s.base.j[date(2026, 12, 7)]["total_kwh"] == pytest.approx(11.077, abs=0.01)
    assert s.base.j[date(2026, 12, 7)]["couleur"] == "ROUGE"  # d'après les index
    assert list(s.ha.ecrits) == capteurs


def test_prioritaire_sur_la_tic():
    cfg = Config(prm=PRM)
    s = svc.Service(cfg, FausseBase(), FauxHA())

    async def scenario():
        await s.lire_etats_initiaux()
        assert s.prm == PRM  # l'entité donne un autre numéro
        await s.sur_valeurs_mqtt({"prm": "12345678901234"})
        assert s.prm == PRM

    asyncio.run(scenario())
    cfg.mode_demo = True
    assert svc.Service(cfg, FausseBase(), FauxHA()).prm is None  # les données fictives ne portent pas le vrai PRM
