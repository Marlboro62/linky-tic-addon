"""Assistant de configuration hors Home Assistant OS : réglages écrits par l'interface, redémarrage, refus dans l'add-on."""

import asyncio
import json

import pytest
from aiohttp.test_utils import TestClient, TestServer

from linky_tic import configuration as conf
from linky_tic import service as svc
from linky_tic.config import charger
from linky_tic.web import application

from .test_service import FausseBase, FauxHA


def test_chargement_selon_les_options(tmp_path, monkeypatch):
    p = tmp_path / "options.json"
    monkeypatch.delenv("SUPERVISOR_TOKEN", raising=False)
    monkeypatch.delenv("HA_TOKEN", raising=False)
    monkeypatch.delenv("HA_WS", raising=False)
    monkeypatch.delenv("HA_REST", raising=False)
    p.write_text(json.dumps({"nb_jours": 14}), encoding="utf-8")
    c = charger(str(p))
    assert c.autonome and not c.configure  # LXC neuf : en attente de l'assistant
    p.write_text(json.dumps({"source": "mqtt", "zlinky_mqtt_hote": "192.168.1.9", "ha_url": "http://192.168.1.10:8123/",
                             "ha_jeton": "abc"}), encoding="utf-8")
    c = charger(str(p))
    assert c.configure and c.source == "mqtt" and c.source_mqtt.hote == "192.168.1.9"
    assert (c.ha_rest, c.ha_ws, c.ha_jeton) == ("http://192.168.1.10:8123/api", "ws://192.168.1.10:8123/api/websocket", "abc")
    monkeypatch.setenv("SUPERVISOR_TOKEN", "x")  # add-on : toujours configuré, jeton du Supervisor
    p.write_text("{}", encoding="utf-8")
    c = charger(str(p))
    assert c.configure and not c.autonome and c.ha_jeton == "x"


def test_validation_et_secrets():
    anciens = {"zlinky_mqtt_mot_de_passe": "ancien", "ha_jeton": "jeton"}
    v = conf.valider({"source": "mqtt", "zlinky_mqtt_hote": " 192.168.1.9 ", "zlinky_mqtt_topic": "zigbee2mqtt/Lixee/",
                      "ha_url": "http://ha:8123/"}, anciens)
    assert v["zlinky_mqtt_hote"] == "192.168.1.9" and v["zlinky_mqtt_topic"] == "zigbee2mqtt/Lixee"
    assert v["zlinky_mqtt_mot_de_passe"] == "ancien" and v["ha_jeton"] == "jeton" and v["ha_url"] == "http://ha:8123"
    assert conf.valider({"source": "mqtt", "zlinky_mqtt_hote": "h"}, anciens)["ha_jeton"] == ""  # sans HA : pas de jeton gardé
    for mauvais, message in (({}, "Choisissez"), ({"source": "mqtt"}, "broker"), ({"source": "ha"}, "jeton"),
                             ({"source": "mqtt", "zlinky_mqtt_hote": "h", "ha_url": "ha:8123"}, "http"),
                             ({"source": "mqtt", "zlinky_mqtt_hote": "h", "zlinky_mqtt_port": "99999"}, "Port")):
        with pytest.raises(ValueError, match=message):
            conf.valider(mauvais, {})
    pub = conf.public({"source": "mqtt", "zlinky_mqtt_mot_de_passe": "s", "ha_jeton": "t", "entite_easf01": "x"})
    assert pub["zlinky_mqtt_mot_de_passe"] is True and pub["ha_jeton"] is True and "entite_easf01" not in pub


def test_routes_de_l_assistant(tmp_path):
    p = tmp_path / "options.json"
    p.write_text(json.dumps({"nb_jours": 20, "entite_easf01": "sensor.x"}), encoding="utf-8")
    s = svc.Service(svc.Config(), FausseBase(), FauxHA())
    s.cfg.autonome, s.cfg.configure, s.cfg.chemin_options = True, False, str(p)
    redemarrages = []
    s.redemarrer = lambda: redemarrages.append(1)

    async def scenario():
        async with TestClient(TestServer(application(s))) as c:
            avant = await (await c.get("/api/configuration")).json()
            refus = await (await c.post("/api/configuration", json={"source": "mqtt"})).json()
            ok = await (await c.post("/api/configuration", json={"source": "mqtt", "zlinky_mqtt_hote": "192.168.1.9",
                                                                 "zlinky_mqtt_mot_de_passe": "secret"})).json()
            apres = await (await c.get("/api/configuration")).json()
            s.cfg.autonome = False  # add-on : réglages dans Home Assistant
            interdit = (await c.post("/api/configuration", json={"source": "mqtt"})).status
        return avant, refus, ok, apres, interdit

    avant, refus, ok, apres, interdit = asyncio.run(scenario())
    assert avant["configure"] is False and avant["source"] is None
    assert refus["ok"] is False and ok["ok"] is True and redemarrages == [1]
    assert apres["source"] == "mqtt" and apres["zlinky_mqtt_mot_de_passe"] is True
    opts = json.loads(p.read_text(encoding="utf-8"))
    assert opts["nb_jours"] == 20 and opts["entite_easf01"] == "sensor.x"  # les autres options sont gardées
    assert opts["zlinky_mqtt_mot_de_passe"] == "secret" and interdit == 403
