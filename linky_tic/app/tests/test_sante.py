"""Watchdog (route de santé) et suivi de la TIC : « TIC en ligne » si le ZLinky a envoyé une valeur récemment."""

import asyncio
from datetime import datetime, timedelta

from aiohttp.test_utils import TestClient, TestServer

from linky_tic import service as svc
from linky_tic.config import Config
from linky_tic.tarifs import PARIS
from linky_tic.web import application

from .test_service import FausseBase, FauxHA

MAINTENANT = datetime(2026, 12, 9, 10, 0, tzinfo=PARIS)


def _service(monkeypatch):
    monkeypatch.setattr(svc, "maintenant", lambda: MAINTENANT)
    return svc.Service(Config(), FausseBase(), FauxHA())


def test_tic_en_ligne(monkeypatch):
    s = _service(monkeypatch)
    assert not s.tic_en_ligne()  # rien reçu
    s._noter_tic("512", (MAINTENANT - timedelta(minutes=3)).isoformat())
    s.instantane["sinsts"] = {"etat": "512"}
    assert s.tic_en_ligne() and s.resume_instantane()["tic_en_ligne"] is True
    s._noter_tic("unavailable", MAINTENANT.isoformat())  # une valeur invalide ne compte pas
    assert s.derniere_tic == MAINTENANT - timedelta(minutes=3)
    s.instantane["sinsts"] = {"etat": "unavailable"}  # ZLinky indisponible dans HA
    assert not s.tic_en_ligne()
    s.instantane["sinsts"] = {"etat": "512"}
    s.derniere_tic = MAINTENANT - timedelta(minutes=16)  # silence de plus de 15 minutes
    assert not s.tic_en_ligne()
    assert s.resume_instantane()["tic_derniere"] == (MAINTENANT - timedelta(minutes=16)).isoformat()


def test_route_sante(monkeypatch):
    s = _service(monkeypatch)

    async def scenario(ping):
        if ping is not None:
            s.base.ping = ping
        async with TestClient(TestServer(application(s))) as c:
            r = await c.get("/api/sante")
            return r.status, await r.json()

    async def ok():
        return None

    async def panne():
        raise ConnectionError("base injoignable")

    statut, corps = asyncio.run(scenario(ok))
    assert statut == 200 and corps["ok"] is True and "version" in corps
    statut, corps = asyncio.run(scenario(panne))
    assert statut == 503 and corps == {"ok": False, "erreur": "base injoignable"}


def test_tic_toujours_en_ligne_en_demo(monkeypatch):
    s = _service(monkeypatch)
    s.cfg.mode_demo = True
    s.derniere_tic = MAINTENANT - timedelta(hours=3)  # le ZLinky fictif n'envoie rien en continu
    assert s.tic_en_ligne() and s.resume_instantane()["tic_derniere"] == MAINTENANT.isoformat()
