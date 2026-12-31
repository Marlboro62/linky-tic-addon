"""Source Zigbee2MQTT : le ZLinky lu directement dans le topic de Zigbee2MQTT, sans Home Assistant."""

import asyncio
import json
from datetime import datetime

import pytest

from linky_tic import service as svc
from linky_tic import source_mqtt as smq
from linky_tic.config import Config
from linky_tic.tarifs import PARIS

from .test_mqtt import boucle_selecteur, port_libre  # noqa: F401 (fixture)
from .test_service import FausseBase, FauxHA

# Extrait d'un vrai message du convertisseur LiXee de Zigbee2MQTT (PRM fictif)
MESSAGE = {
    "current_tier1_summ_delivered": 14252.329, "current_tier2_summ_delivered": 12218.625,
    "current_tier3_summ_delivered": 1965.059, "current_tier4_summ_delivered": 1214.246,
    "current_tier5_summ_delivered": 478.741, "current_tier6_summ_delivered": 506.454,
    "current_summ_delivered": 30635.46, "current_price": "HP BLANC", "current_tarif": "TEMPO",
    "status_register": "423ACC01", "apparent_power": 458, "active_power": 314, "active_power_max": 2420,
    "available_power": 6, "site_id": "12345678901234", "linkquality": 120,
    "status_register_breakout": {"tempo_demain": "UNDEF"},
}


def test_lecture_du_message():
    v = smq.lire(json.dumps(MESSAGE).encode())
    assert v["easf01"] == "14252.329" and v["easf06"] == "506.454" and v["east"] == "30635.46"
    assert (v["ltarf"], v["ngtf"], v["stge"], v["prm"], v["pref"]) == ("HP BLANC", "TEMPO", "423ACC01", "12345678901234", "6")
    assert (v["sinsts"], v["ccasn"], v["smaxsn"]) == ("458", "314", "2420")
    assert "linkquality" not in v and smq.lire("[1, 2]") == {}
    c = smq.SourceMqtt.depuis_options({"zlinky_mqtt_hote": " 192.168.1.9 ", "zlinky_mqtt_port": "1884",
                                       "zlinky_mqtt_topic": "zigbee2mqtt/Lixee/"})
    assert (c.hote, c.port, c.topic) == ("192.168.1.9", 1884, "zigbee2mqtt/Lixee")


def test_valeurs_enregistrees_seulement_si_elles_changent(monkeypatch):
    instants = iter(datetime(2026, 12, 9, 10, m, tzinfo=PARIS) for m in range(60))
    monkeypatch.setattr(svc, "maintenant", lambda: next(instants))
    base = FausseBase()
    s = svc.Service(Config(), base, FauxHA())

    async def scenario():
        await s.sur_valeurs_mqtt(smq.lire(MESSAGE))
        await s.sur_valeurs_mqtt(smq.lire(MESSAGE))  # republié à l'identique : rien de nouveau
        await s.sur_valeurs_mqtt(smq.lire({**MESSAGE, "current_tier4_summ_delivered": 1214.5}))

    asyncio.run(scenario())
    assert s.prm == "12345678901234" and s.puissance_kva == 6
    assert len(base.r["easf04"]) == 2 and len(base.r["easf01"]) == 1 and len(base.t["stge"]) == 1
    assert s.resume_instantane()["ltarf"] == "HP BLANC" and s.tic_en_ligne()


def test_ecoute_sur_un_broker(boucle_selecteur, monkeypatch):  # noqa: F811
    amqtt = pytest.importorskip("amqtt.broker")
    aiomqtt = pytest.importorskip("aiomqtt")
    port = port_libre()
    recus: list[dict] = []
    etats: list[bool] = []

    async def scenario():
        broker = amqtt.Broker({"listeners": {"default": {"type": "tcp", "bind": f"127.0.0.1:{port}"}},
                               "plugins": {"amqtt.plugins.authentication.AnonymousAuthPlugin": {"allow_anonymous": True}}})
        await broker.start()
        try:
            src = smq.SourceMqtt(hote="127.0.0.1", port=port, topic="zigbee2mqtt/Lixee")

            async def rappel(v):
                recus.append(v)

            tache = asyncio.create_task(smq.ecouter(src, rappel, lambda ok, err: etats.append(ok)))
            for _ in range(50):
                if etats:
                    break
                await asyncio.sleep(0.1)
            async with aiomqtt.Client("127.0.0.1", port, identifier="z2m-essai") as c:
                await c.publish("zigbee2mqtt/Lixee", json.dumps(MESSAGE), qos=1)
                await c.publish("zigbee2mqtt/autre", json.dumps(MESSAGE), qos=1)  # autre appareil : ignoré
            for _ in range(50):
                if recus:
                    break
                await asyncio.sleep(0.1)
            tache.cancel()
            try:
                await tache
            except asyncio.CancelledError:
                pass
        finally:
            try:
                await asyncio.wait_for(broker.shutdown(), timeout=5)
            except (asyncio.TimeoutError, Exception):  # noqa: BLE001
                pass

    asyncio.run(scenario())
    assert etats and etats[0] is True
    assert len(recus) == 1 and recus[0]["easf01"] == "14252.329"


def test_triphase_lit_la_puissance_totale():
    """En triphasé, « apparent_power » n'est que la phase 1 : c'est le total qui compte."""
    v = smq.lire({"apparent_power": 500, "apparent_power_ph_b": 700, "apparent_power_ph_c": 0, "total_apparent_power": 1200})
    assert v["sinsts"] == "1200" and v["triphase"] == "1"
    assert "sinsts" not in smq.lire({"apparent_power": 500, "active_power_max_ph_b": 700})  # total inconnu : rien de faux
    mono = smq.lire({"apparent_power": 500, "apparent_power_ph_b": None, "active_power_max_ph_b": 0, "total_apparent_power": 0})
    assert mono == {"sinsts": "500"}


def test_triphase_en_mode_historique():
    """Mode historique : PAPP est déjà le total, seules les intensités trahissent le triphasé."""
    v = smq.lire({"apparent_power": 1500, "rms_current_ph_b": 0, "rms_current_max_ph_b": 60, "available_power": 20})
    assert v == {"sinsts": "1500", "pref": "20", "triphase": "1"}
    assert "triphase" not in smq.lire({"apparent_power": 1500, "rms_current_ph_b": 0, "rms_current_max_ph_b": 65535})


def test_deux_installations_sur_le_meme_broker(boucle_selecteur):  # noqa: F811
    """L'add-on et un NAS sur le même broker : avec le même nom de connexion, le broker coupait l'un puis l'autre."""
    amqtt = pytest.importorskip("amqtt.broker")
    aiomqtt = pytest.importorskip("aiomqtt")
    port = port_libre()
    recus: list[list[dict]] = [[], []]
    etats: list[list[bool]] = [[], []]

    async def scenario():
        broker = amqtt.Broker({"listeners": {"default": {"type": "tcp", "bind": f"127.0.0.1:{port}"}},
                               "plugins": {"amqtt.plugins.authentication.AnonymousAuthPlugin": {"allow_anonymous": True}}})
        await broker.start()
        taches = []
        try:
            src = smq.SourceMqtt(hote="127.0.0.1", port=port, topic="zigbee2mqtt/Lixee")
            for i in range(2):
                async def rappel(v, i=i):
                    recus[i].append(v)

                taches.append(asyncio.create_task(smq.ecouter(src, rappel, lambda ok, err, i=i: etats[i].append(ok))))
                for _ in range(50):
                    if etats[i]:
                        break
                    await asyncio.sleep(0.1)
            async with aiomqtt.Client("127.0.0.1", port, identifier="z2m-essai") as c:
                await c.publish("zigbee2mqtt/Lixee", json.dumps(MESSAGE), qos=1)
            for _ in range(20):
                if all(recus):
                    break
                await asyncio.sleep(0.1)
        finally:
            for t in taches:
                t.cancel()
            await asyncio.gather(*taches, return_exceptions=True)
            try:
                await asyncio.wait_for(broker.shutdown(), timeout=5)
            except (asyncio.TimeoutError, Exception):  # noqa: BLE001
                pass

    asyncio.run(scenario())
    assert etats == [[True], [True]]  # aucune coupure
    assert len(recus[0]) == 1 and len(recus[1]) == 1


def test_nom_de_connexion_mqtt():
    """Différent à chaque fois, et 23 caractères au plus : la limite que tous les brokers acceptent."""
    for role in ("zlinky", "envoi", "lire", "test", "essai"):
        noms = {smq.identifiant(role) for _ in range(20)}
        assert len(noms) == 20 and all(n.startswith(f"linky-tic-{role}-") and len(n) <= 23 for n in noms)
