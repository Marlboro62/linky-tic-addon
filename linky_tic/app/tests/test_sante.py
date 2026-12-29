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


def test_puissance_figee(monkeypatch):
    """Index qui avancent sans que la puissance change : signalé après 3 h et 1 kWh, jusqu'au prochain changement."""
    s = _service(monkeypatch)
    debut = MAINTENANT

    def pose(heures, kwh, va="1810", quand="2026-12-09T09:00:00+01:00", east=None):
        monkeypatch.setattr(svc, "maintenant", lambda: debut + timedelta(hours=heures))
        s.instantane["sinsts"] = {"etat": va, "instant": quand}
        s.instantane["easf01"] = {"etat": str(kwh)}
        if east is not None:
            s.instantane["east"] = {"etat": str(east)}
        return s.resume_instantane()["puissance_figee"]

    assert pose(0, 100) is None
    assert pose(2, 104) is None  # trop tôt
    assert pose(4, 100.4) is None  # petite consommation régulière : possible
    assert pose(4, 101.5) == "2026-12-09T09:00:00+01:00"
    assert pose(4, 101.5, east=5000) == "2026-12-09T09:00:00+01:00"  # index apparu depuis : ignoré
    assert pose(4, 101.5, va="1820", quand="2026-12-09T14:00:00+01:00") is None  # elle a changé
    assert pose(8, 100, quand="2026-12-09T14:00:00+01:00", east=5002) == "2026-12-09T14:00:00+01:00"  # EAST seul avance
    assert pose(9, 110, va="unavailable") is None
    assert pose(10, 110, quand="2026-12-09T14:00:00+01:00") is None  # nouveau repère après une absence


def test_puissance_figee_notifiee_une_fois():
    from linky_tic import notifications as nt

    inst = {"puissance_figee": "2026-12-09T09:00:00+01:00", "tic_en_ligne": True}
    a = nt.evaluer(nt.ConfigNotif(actif=True), {"instantane": inst}, MAINTENANT.date(), MAINTENANT)
    assert [x.cle for x in a] == ["figee:2026-12-09T09:00:00+01:00"] and "reconfigurez" in a[0].message
    assert not nt.evaluer(nt.ConfigNotif(actif=True, alertes={"puissance_figee": False}), {"instantane": inst}, MAINTENANT.date(), MAINTENANT)
