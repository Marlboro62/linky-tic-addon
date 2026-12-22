"""Export MQTT : contenu publié, puis lu sur un vrai broker (amqtt, démarré pour le test)."""

import asyncio
import json
import socket
import sys
from datetime import date

import pytest

from linky_tic import mqtt_export as mq
from linky_tic import service as svc
from linky_tic.config import Config

from .test_service import FausseBase, FauxHA

# Entités réservées aux compteurs qui publient l'index d'injection (production solaire)
N_INJECTION = sum("injection" in e[9] for e in mq.ENTITES)


def test_configuration():
    c = mq.ConfigMqtt.depuis({"hote": " mqtt.local ", "port": "99999", "qos": "5", "prefixe": "/maison/linky/", "intervalle": "0"})
    assert (c.hote, c.port, c.qos, c.prefixe, c.intervalle) == ("mqtt.local", 65535, 2, "maison/linky", 1)
    assert mq.ConfigMqtt.depuis({"mot_de_passe": "x"}).public()["mot_de_passe"] is True
    assert mq.categorie("linky_tic/123/reseau/tempo", "linky_tic") == "Réseau"
    assert mq.categorie("linky_tic/123/consommation/hier", "linky_tic") == "Consommation"


def test_topics_json():
    t = dict(mq.topics("12345678901234", "linky_tic", {"consommation/hier": {"jour": date(2026, 12, 8), "kwh": 11.1}, "vide": None}))
    assert list(t) == ["linky_tic/12345678901234/consommation/hier"]
    assert json.loads(t["linky_tic/12345678901234/consommation/hier"]) == {"jour": "2026-12-08", "kwh": 11.1}


def test_decouverte_home_assistant():
    cfg = mq.ConfigMqtt.depuis({"prefixe": "linky_tic"})
    assert cfg.decouverte and cfg.prefixe_decouverte == "homeassistant"
    msgs = dict(mq.decouverte("12345678901234", cfg, "0.4.0-beta26"))
    # clés uniques ; sans index d'injection (EAIT), son entité n'est pas publiée
    assert len(msgs) == len(mq.ENTITES) - N_INJECTION and len(mq.ENTITES) == len({e[0] for e in mq.ENTITES})
    c = json.loads(msgs["homeassistant/sensor/linky_tic_12345678901234/puissance_apparente/config"])
    assert c["unique_id"] == "linky_tic_12345678901234_puissance_apparente"
    assert c["state_topic"] == "linky_tic/12345678901234/instantane"
    assert c["value_template"] == "{{ value_json.sinsts_va | default(None) }}"
    assert (c["unit_of_measurement"], c["device_class"], c["state_class"]) == ("VA", "apparent_power", "measurement")
    assert c["device"]["sw_version"] == "0.4.0-beta26" and c["availability_topic"].endswith("/etat")
    b = json.loads(msgs["homeassistant/sensor/linky_tic_12345678901234/ejp_demain/config"])
    assert "'Oui' if v else 'Non'" in b["value_template"]  # et non « Activé / Désactivé »
    st = json.loads(msgs["homeassistant/sensor/linky_tic_12345678901234/mois_statut/config"])
    assert "'depassement': 'Dépassement'" in st["value_template"]
    t = json.loads(msgs["homeassistant/binary_sensor/linky_tic_12345678901234/tic_en_ligne/config"])
    assert t["value_template"] == "{{ 'ON' if (value_json.tic_en_ligne) else 'OFF' }}" and t["device_class"] == "connectivity"
    i = json.loads(msgs["homeassistant/sensor/linky_tic_12345678901234/index_03/config"])
    assert i["enabled_by_default"] is False and "value_json.index.easf03" in i["value_template"]
    t = json.loads(msgs["homeassistant/sensor/linky_tic_12345678901234/tempo_rouges_restants/config"])
    assert "value_json.restants.ROUGE" in t["value_template"]


def test_enrichir():
    c = mq.enrichir({"reseau/pp": {"jours": [{"jour": "2026-12-09", "statut": "non_pp"}, {"jour": "2026-12-10", "statut": "pp"}]},
                     "reseau/ecowatt": {"jours": [{"jour": "2026-12-09", "niveau": 2}]},
                     "comparatif": {"moins_cheres": [{"ecart": -108.18}]}}, date(2026, 12, 9))
    assert (c["reseau/pp"]["aujourdhui"], c["reseau/pp"]["demain"]) == ("Normal", "Jour PP")
    assert (c["reseau/ecowatt"]["aujourdhui"], c["reseau/ecowatt"]["demain"]) == ("Système électrique tendu", None)
    assert c["comparatif"]["economie"] == 108.18
    assert mq.enrichir({"comparatif": {"moins_cheres": [{"ecart": 0.0}]}}, date(2026, 12, 9))["comparatif"]["economie"] == 0.0


def port_libre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture
def boucle_selecteur():
    """aiomqtt (paho) a besoin d'une boucle « selector » sous Windows."""
    if sys.platform == "win32":
        politique = asyncio.get_event_loop_policy()
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
        yield
        asyncio.set_event_loop_policy(politique)
    else:
        yield


def test_publication_et_lecture_sur_un_broker(boucle_selecteur, monkeypatch):
    """Un abonné écoute en direct pendant la publication : tous les topics doivent lui parvenir. (La relecture des
    messages conservés n'est vérifiée que sur « etat » : amqtt, le broker de test, les conserve mal, contrairement à
    Mosquitto.)"""
    amqtt = pytest.importorskip("amqtt.broker")
    aiomqtt = pytest.importorskip("aiomqtt")
    monkeypatch.setattr(svc, "aujourd_hui", lambda: date(2026, 12, 8))
    port = port_libre()

    async def scenario():
        broker = amqtt.Broker({"listeners": {"default": {"type": "tcp", "bind": f"127.0.0.1:{port}"}},
                               "plugins": {"amqtt.plugins.authentication.AnonymousAuthPlugin": {"allow_anonymous": True}}})
        await broker.start()
        recus: dict[str, str] = {}
        try:
            async with aiomqtt.Client("127.0.0.1", port, identifier="abonne-test") as abonne:
                await abonne.subscribe("test/#", qos=1)

                async def ecouter():
                    async for m in abonne.messages:
                        recus[str(m.topic)] = m.payload.decode()
                        if str(m.topic).endswith("/etat"):  # publié en dernier
                            return
                tache = asyncio.create_task(ecouter())
                base = FausseBase()
                s = svc.Service(Config(), base, FauxHA())
                s.prm = "12345678901234"
                s.signaux = {"tempo": {"donnees": {"saison": "2026-2027", "aujourdhui": "BLANC", "calendrier": {"2026-12-08": "BLANC"}}, "maj": "t"}}
                await base.ecrire_etat("mqtt", {"actif": True, "broker_ha": False, "hote": "127.0.0.1", "port": port,
                                                "prefixe": "test/linky", "prefixe_decouverte": "test/ha", "qos": 1})
                dernier = await asyncio.wait_for(s.publier_mqtt(), timeout=30)
                await asyncio.wait_for(tache, timeout=15)
            relus = await asyncio.wait_for(mq.lire(await s.config_mqtt(), s.prm, silence=3, maximum=10), timeout=30)
            etat = await asyncio.wait_for(mq.dernier_etat(await s.config_mqtt(), s.prm, delai=5), timeout=30)
            return dernier, recus, relus, etat
        finally:
            try:  # amqtt s'arrête parfois mal (connexions encore ouvertes) : sans conséquence pour le test
                await asyncio.wait_for(broker.shutdown(), timeout=5)
            except (asyncio.TimeoutError, Exception):  # noqa: BLE001
                pass
    dernier, recus, relus, etat = asyncio.run(scenario())
    p = "test/linky/12345678901234/"
    assert dernier["messages"] == len(recus) >= 9
    assert etat["publie_le"] == json.loads(recus[p + "etat"])["publie_le"]  # relu pour repérer un autre add-on
    assert {p + "etat", p + "instantane", p + "consommation/annee", p + "reseau/tempo", p + "mensuel"} <= set(recus)
    tempo = json.loads(recus[p + "reseau/tempo"])
    assert tempo["aujourdhui"] == "BLANC" and "calendrier" not in tempo  # calendrier non publié (trop gros)
    conf = json.loads(recus["test/ha/sensor/linky_tic_12345678901234/couleur_aujourdhui/config"])
    assert conf["state_topic"] == p + "instantane" and conf["device"]["identifiers"] == ["linky_tic_12345678901234"]
    assert dernier["entites"] == len(mq.ENTITES) - N_INJECTION  # sans index d'injection ni production
    assert relus and all(m["topic"].startswith(p) for m in relus)
    assert {m["categorie"] for m in relus} <= {"État", "Instantané", "Consommation", "Mensualité", "Réseau", "Comparatif", "Autre"}
