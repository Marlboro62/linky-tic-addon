"""Saisie manuelle d'une grille datée par l'API : prix TTC ou HT (facture), abonnement seul, suppression."""

import asyncio
from datetime import date

import pytest
from aiohttp.test_utils import TestClient, TestServer

from linky_tic import service as svc
from linky_tic.config import Config
from linky_tic.facturation import Taux
from linky_tic.web import application

from .test_service import FausseBase, FauxHA

HT_AOUT_2025 = {"BLEU": {"HC": "0,0727", "HP": "0,0945"}, "BLANC": {"HC": "0,0859", "HP": "0,1142"},
                "ROUGE": {"HC": "0,0917", "HP": "0,5090"}}


def _client(base):
    s = svc.Service(Config(), base, FauxHA())
    return TestClient(TestServer(application(s)))


def test_saisie_ht_abonnement_et_suppression():
    async def scenario():
        base = FausseBase()
        base.tx = {date(2025, 8, 1): Taux(date(2025, 8, 1), 2.998, 20, 20)}
        async with _client(base) as c:
            r = await c.post("/api/prix", json={"debut": "2025-08-01", "ht": True, "prix": HT_AOUT_2025,
                                                "abonnement": "11,10", "cta": "1,817"})
            assert r.status == 200, await r.text()
            d = await r.json()
            assert d["prix"]["ROUGE"]["HP"] == pytest.approx(0.6468, abs=6e-5)
            assert d["abonnement"] == pytest.approx(15.50, abs=0.01)
            # abonnement seul, en TTC, à une autre date
            r = await c.post("/api/prix", json={"debut": "2026-10-13", "abonnement": "15,80"})
            assert r.status == 200, await r.text()
            # grille incomplète refusée
            r = await c.post("/api/prix", json={"debut": "2026-02-01", "prix": {"BLEU": {"HC": "0,13"}}})
            assert r.status == 400
            g = await (await c.get("/api/prix")).json()
            assert [x["debut"] for x in g] == ["2026-10-13", "2025-08-01"]
            assert g[0]["prix"] is None and g[0]["abonnement"] == 15.8
            assert g[1]["prix"]["BLEU"]["HC"] == pytest.approx(0.1232, abs=6e-5)
            r = await c.delete("/api/prix/2025-08-01")
            assert r.status == 200
            g = await (await c.get("/api/prix")).json()
            assert [x["debut"] for x in g] == ["2026-10-13"]
            await asyncio.sleep(0.05)  # laisse finir le recalcul lancé en fond
    asyncio.run(scenario())
