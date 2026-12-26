"""Aucune valeur reçue à cause d'un réglage : l'interface le dit, au lieu d'annoncer un ZLinky hors ligne."""
import asyncio
from datetime import timedelta

import pytest

from linky_tic import service as svc
from linky_tic.config import Config

from .test_service import FausseBase, FauxHA


class SansZLinky(FauxHA):
    async def etats(self):
        return [{"entity_id": "sensor.zlinky_sinsts", "state": "540", "attributes": {}}]


class ZLinkyMuet(FauxHA):
    async def etats(self):
        return [{"entity_id": "sensor.lixee_sinsts", "state": "unavailable", "attributes": {}}]


@pytest.mark.parametrize(("ha", "attendu"), [(SansZLinky, "entites"), (ZLinkyMuet, None), (FauxHA, None)])
def test_entites_introuvables(ha, attendu):
    async def scenario():
        s = svc.Service(Config(), FausseBase(), ha())
        assert s.tic_probleme() is None  # états pas encore lus : on ne sait pas
        await s.lire_etats_initiaux()
        assert s.resume_instantane()["tic_probleme"] == attendu

    asyncio.run(scenario())


def test_entite_apparue_ensuite():
    async def scenario():
        s = svc.Service(Config(), FausseBase(), SansZLinky())
        await s.lire_etats_initiaux()
        t = svc.maintenant().isoformat()
        await s.sur_changement({"data": {"entity_id": "sensor.lixee_sinsts", "new_state": {
            "state": "540", "last_changed": t, "last_updated": t, "attributes": {}}}})
        assert s.tic_probleme() is None and s.tic_en_ligne()

    asyncio.run(scenario())


def test_topic_sans_message():
    async def scenario():
        s = svc.Service(Config(source="mqtt"), FausseBase(), FauxHA())
        s.source_etat = {"connecte": True, "erreur": None}
        assert s.tic_probleme() is None  # le premier message peut encore arriver
        s._demarrage -= timedelta(minutes=3)
        assert s.tic_probleme() == "topic"
        s.source_etat = {"connecte": False, "erreur": "refusé"}
        assert s.tic_probleme() is None  # c'est le broker qui est en cause, déjà affiché
        s.source_etat = {"connecte": True, "erreur": None}
        await s.sur_valeurs_mqtt({"sinsts": "540"})
        assert s.tic_probleme() is None

    asyncio.run(scenario())
