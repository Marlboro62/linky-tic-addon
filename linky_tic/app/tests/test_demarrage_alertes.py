"""Publication dès le démarrage, deux add-ons sur le même compteur, export activé qui n'envoie rien."""

import asyncio
import json
from datetime import date, timedelta

import pytest

from linky_tic import exports as exp
from linky_tic import mqtt_export as mq
from linky_tic import service as svc
from linky_tic.config import Config

from .test_service import FausseBase, FauxHA


def test_publie_sans_attendre_le_cycle(monkeypatch):
    """Le premier passage de la boucle a lieu avant la connexion : elle est réveillée à la fin du rattrapage, et l'export
    MQTT attend le numéro du compteur (jamais de topic « inconnu »)."""
    monkeypatch.setattr(svc, "aujourd_hui", lambda: date(2026, 12, 8))
    cycles, exports = [], []

    async def scenario():
        ha, base = FauxHA(), FausseBase()
        ha.connecte.clear()
        s = svc.Service(Config(), base, ha)
        await base.ecrire_etat("mqtt", {"actif": True, "hote": "x", "broker_ha": False})

        async def cycle():
            cycles.append(s.prm)

        async def publier_mqtt():
            exports.append(s.prm)
        s.cycle, s.publier_mqtt = cycle, publier_mqtt
        taches = [asyncio.create_task(s.boucle()), asyncio.create_task(s.boucle_mqtt())]
        await asyncio.sleep(0.05)
        assert not cycles and not exports
        ha.connecte.set()
        await s.demarrer()
        await asyncio.sleep(0.05)
        assert cycles == exports == ["12345678901234"]
        await s.demarrer()  # reconnexion à Home Assistant : publié de nouveau tout de suite, une seule fois
        await asyncio.sleep(0.05)
        assert len(cycles) == len(exports) == 2
        for t in taches:
            t.cancel()
    asyncio.run(scenario())


def test_attend_que_home_assistant_ait_demarre(monkeypatch):
    vrai = asyncio.sleep
    monkeypatch.setattr(svc.asyncio, "sleep", lambda s: vrai(0))
    reponses = [{"state": "STARTING"}, OSError("coupé"), {"state": "RUNNING"}]

    async def scenario():
        ha = FauxHA()

        async def commande(nom, delai=None):
            r = reponses.pop(0)
            if isinstance(r, Exception):
                raise r
            return r
        ha.commande = commande
        s = svc.Service(Config(), FausseBase(), ha)
        await s._publier_sans_attendre()
        assert not reponses and s._pret.is_set() and s._reveil_cycle.is_set()
    asyncio.run(scenario())


def _service_mqtt(monkeypatch, broker, retain=True):
    """Service relié à un faux broker : un dictionnaire {topic: charge} de messages conservés."""
    async def publier(cfg, messages, conserves=()):
        if retain:
            broker.update(messages)
        return len(messages)

    async def dernier_etat(cfg, prm, delai=1.5):
        charge = broker.get(f"{cfg.prefixe}/{prm}/etat")
        return json.loads(charge) if charge else None
    monkeypatch.setattr(mq, "publier", publier)
    monkeypatch.setattr(mq, "dernier_etat", dernier_etat)
    s = svc.Service(Config(), FausseBase(), FauxHA())
    s.prm = "12345678901234"
    n = iter(range(100))

    async def contenu(age_max=None):
        return {"etat": {"version": "2.2.0", "publie_le": f"moi-{next(n)}"}}
    s.contenu_partage = contenu
    return s


@pytest.mark.parametrize("retain", [True, False])
def test_autre_linky_tic_sur_le_meme_compteur(monkeypatch, retain):
    broker = {"linky_tic/12345678901234/etat": json.dumps({"version": "0.9.9", "publie_le": "ancien"})}
    s = _service_mqtt(monkeypatch, broker, retain)

    def autre(n):
        broker["linky_tic/12345678901234/etat"] = json.dumps({"version": "2.1.0", "publie_le": f"autre-{n}"})

    async def scenario():
        await s.base.ecrire_etat("mqtt", {"actif": True, "hote": "x", "broker_ha": False, "decouverte": False})
        for _ in range(3):  # seul : un ancien message conservé, ou les siens, ne sont pas un doublon
            await s.publier_mqtt()
        assert s.mqtt_doublon is None
        autre(1)
        await s.publier_mqtt()
        assert s.mqtt_doublon == "2.1.0"
        await s.publier_mqtt()
        assert s.mqtt_doublon == "2.1.0"  # gardé quelque temps : l'autre peut publier moins souvent
        assert sum("Un autre Linky TIC" in j["message"] for j in s.journal) == 1
        debut = svc.maintenant()
        monkeypatch.setattr(svc, "maintenant", lambda: debut + timedelta(minutes=30))
        await s.publier_mqtt()
        assert s.mqtt_doublon is None
        await s.base.ecrire_etat("mqtt", {"actif": True, "hote": "y", "broker_ha": False, "decouverte": False})
        autre(2)
        await s.publier_mqtt()  # nouveau broker : le message trouvé sert de repère
        assert s.mqtt_doublon is None
    asyncio.run(scenario())


def test_lecture_refusee_n_empeche_pas_de_publier(monkeypatch):
    s = _service_mqtt(monkeypatch, {})

    async def refus(*a, **k):
        raise OSError("lecture refusée")
    monkeypatch.setattr(mq, "dernier_etat", refus)

    async def scenario():
        await s.base.ecrire_etat("mqtt", {"actif": True, "hote": "x", "broker_ha": False, "decouverte": False})
        assert (await s.publier_mqtt())["messages"] == 1
    asyncio.run(scenario())


def test_probleme_d_un_export():
    ok = exp.ConfigExport(type="influxdb", actif=True, url="http://x:8086", base="linky")
    p = svc.Service.probleme_export
    assert p(ok, None) is None and p(ok, {"resultat": "ok"}) is None
    assert p(ok, {"resultat": "échec : refusé"}) == "échec : refusé"
    vide = exp.ConfigExport(type="influxdb", actif=True, url="", base="linky")
    assert "URL attendue" in p(vide, None)
    vide.actif = False
    assert p(vide, None) is None
