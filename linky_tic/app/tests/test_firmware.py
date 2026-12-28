"""Firmware du ZLinky : version installée, versions publiées par LiXee, retard."""
import asyncio

import pytest

from linky_tic import firmware as fw
from linky_tic import service as svc
from linky_tic import source_mqtt as smq
from linky_tic.config import Config

from .test_service import FausseBase, FauxHA


@pytest.mark.parametrize("texte, attendu", [
    ("4000-0017", 17), ("4000-0018\x00", 18), ("0x00000011", 17), ("17", 17), (18, 18),
    ("4.2.1", None), ("", None), (None, None), ("0x00000000", None), ("0xFFFFFFFF", None), ("4000-0000", None)])
def test_numero(texte, attendu):
    assert fw.numero(texte) == attendu


def test_publications_stables_seulement():
    p = [{"tag_name": "v18.0"}, {"tag_name": "v19.0", "prerelease": True}, {"tag_name": "v18.0-beta1"}, {"tag_name": "V3.0"},
         {"tag_name": "v20.0", "draft": True}, {"tag_name": "essai"}, {"tag_name": None}]
    assert fw.lire(p) == [3, 18]


def test_resume():
    assert fw.resume(None, [18]) is None
    assert fw.resume(17, []) == {"installe": 17, "derniere": None, "retard": 0, "page": fw.PAGE}
    assert (r := fw.resume(17, [16, 17, 18]))["derniere"] == 18 and r["retard"] == 1
    assert (r := fw.resume(19, [17, 18]))["derniere"] == 19 and r["retard"] == 0  # préversion installée


def test_defaut_signale_en_v18():
    """Valeurs figées en heures creuses : signalé aux contrats HC et Tempo, tant que la v18 est la dernière."""
    assert "alerte" not in fw.resume(17, [17, 18], "BASE")
    assert fw.resume(17, [17, 18], "HC")["alerte"] == fw.resume(18, [18], "TEMPO")["alerte"] == fw.SIGNALEES[18]
    assert fw.resume(18, [], "HC")["alerte"] and "alerte" not in fw.resume(17, [], "HC")
    assert "alerte" not in fw.resume(18, [18, 19], "HC")


class HA(FauxHA):
    appareil = {"id": "z", "manufacturer": "LiXee", "model": "Lixee ZLinky", "sw_version": "4000-0017"}

    async def commande(self, type_, delai=300, **donnees):
        if type_ == "config/entity_registry/list":
            return [{"entity_id": "sensor.lixee_sinsts", "device_id": "z"}, {"entity_id": "sensor.autre", "device_id": "a"},
                    {"entity_id": "update.lixee", "device_id": "z"}, {"entity_id": "update.autre", "device_id": "a"}]
        return [{"id": "a", "manufacturer": "LiXee", "sw_version": "4000-0009"}, self.appareil]


def test_version_lue_dans_home_assistant():
    async def scenario():
        s = svc.Service(Config(), FausseBase(), HA())
        await s.lire_firmware()
        assert s.resume_instantane()["firmware"]["installe"] == 17
        ha = HA()
        ha.appareil = {"id": "z", "manufacturer": "GCE", "model": "Eco-Devices", "sw_version": "17"}
        autre = svc.Service(Config(), FausseBase(), ha)
        await autre.lire_firmware()
        assert autre.resume_instantane()["firmware"] is None  # pas un ZLinky

    asyncio.run(scenario())


@pytest.mark.parametrize("installee, attendu", [
    (18, 18), ("0x00000012", 18), (17, 17), (16, 17), (-1, 17), (None, 17), ("inconnue", 17)])
def test_version_de_l_entite_de_mise_a_jour(installee, attendu):
    """Après une mise à jour, la fiche de l'appareil garde parfois l'ancienne version : la plus récente l'emporte."""
    class AvecMaj(HA):
        async def etats(self):
            return [*await super().etats(), {"entity_id": "update.autre", "state": "off", "attributes": {"installed_version": 40}},
                    {"entity_id": "update.lixee", "state": "off", "attributes": {"installed_version": installee}}]

    s = svc.Service(Config(), FausseBase(), AvecMaj())
    asyncio.run(s.lire_firmware())
    assert s.firmware == attendu


def test_version_lue_dans_zigbee2mqtt():
    async def scenario():
        s = svc.Service(Config(), FausseBase(), FauxHA())
        await s.sur_valeurs_mqtt(smq.lire({"apparent_power": 500, "update": {"installed_version": 17, "latest_version": 17}}))
        assert s.firmware == 17
        await s.sur_valeurs_mqtt(smq.lire({"apparent_power": 510, "update": {"state": "idle"}}))
        assert s.firmware == 17

    asyncio.run(scenario())


def test_boucle_sans_internet(monkeypatch):
    s, attentes = svc.Service(Config(), FausseBase(), HA()), []

    async def telecharger():
        if not attentes:
            raise OSError("pas d'Internet")
        return [17, 18]

    async def dormir(duree):
        attentes.append(duree)
        if len(attentes) == 2:
            raise asyncio.CancelledError

    monkeypatch.setattr(fw, "telecharger", telecharger)
    monkeypatch.setattr(svc.asyncio, "sleep", dormir)
    with pytest.raises(asyncio.CancelledError):
        asyncio.run(s.boucle_firmware())
    assert s.resume_instantane()["firmware"]["retard"] == 1 and attentes == [60, 600]
