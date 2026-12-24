"""Corrections de la base, export et restauration (PostgreSQL réel), envoi WebDAV (faux serveur)."""

import asyncio
import gzip
import os
from datetime import UTC, date, datetime
from pathlib import Path

import pytest
from aiohttp import web
from aiohttp.test_utils import TestServer

from linky_tic import sauvegarde as sv
from linky_tic import service as svc
from linky_tic.config import Config
from linky_tic.db import Base

from .test_service import FausseBase, FauxHA


def test_couleur_manuelle_prioritaire_et_retirable(monkeypatch):
    monkeypatch.setattr(svc, "aujourd_hui", lambda: date(2026, 12, 8))

    async def scenario():
        base = FausseBase()
        s = svc.Service(Config(), base, FauxHA())
        await base.noter_couleur(date(2026, 12, 5), "BLANC", "stge")
        await s.corriger_couleur(date(2026, 12, 5), "BLEU")
        await base.noter_couleur(date(2026, 12, 5), "BLANC", "stge")  # le compteur ne l'écrase pas
        assert base.c[date(2026, 12, 5)] == ("BLEU", "manuel")
        await s.corriger_couleur(date(2026, 12, 5), None)
        assert date(2026, 12, 5) not in base.c
        assert any("Correction" in j["message"] for j in s.journal)
    asyncio.run(scenario())


def test_suppression_de_releves_et_recalcul(monkeypatch):
    monkeypatch.setattr(svc, "aujourd_hui", lambda: date(2026, 12, 8))

    async def scenario():
        base = FausseBase()
        s = svc.Service(Config(), base, FauxHA())
        t = [datetime(2026, 12, 7, h, tzinfo=UTC) for h in range(4)]
        await base.ajouter_releves("easf01", [(t[0], 100.0), (t[1], 9999.0), (t[2], 100.4), (t[3], 100.6)], "temps_reel")
        n = await s.supprimer_releves("easf01", t[1], t[2])
        assert n == 1 and sorted(base.r["easf01"]) == [t[0], t[2], t[3]]
    asyncio.run(scenario())


# ---------------------------------------------------------------------- export et restauration réels


@pytest.fixture(scope="module")
def pg(tmp_path_factory):
    pgserver = pytest.importorskip("pgserver")
    os.environ["LINKY_TIC_PG_BIN"] = str(Path(pgserver.__file__).parent / "pginstall" / "bin")
    serveur = pgserver.get_server(str(tmp_path_factory.mktemp("pgsv")), cleanup_mode="stop")
    serveur.psql("CREATE DATABASE linky_tic_sv;")
    yield serveur.get_uri("linky_tic_sv")
    serveur.cleanup()


def test_export_puis_restauration(pg):
    async def scenario():
        base = await Base.ouvrir(pg)
        try:
            await base.ajouter_releves("easf01", [(datetime(2026, 12, 7, tzinfo=UTC), 123.4)], "temps_reel")
            export = await sv.exporter(pg)
            assert export[:2] == b"\x1f\x8b" and b"releve" in gzip.decompress(export)
            await base.ajouter_releves("easf01", [(datetime(2026, 12, 8, tzinfo=UTC), 999.0)], "temps_reel")
            await sv.restaurer(pg, export)
            async with base.pool.acquire() as c:
                valeurs = [r["valeur"] for r in await c.fetch("SELECT valeur FROM releve WHERE grandeur='easf01' ORDER BY instant")]
            assert valeurs == [123.4]  # état de l'export
            with pytest.raises(ValueError):
                await sv.restaurer(pg, gzip.compress(b"SELECT 1;"))
            # un SQL invalide est refusé sans rien modifier (une seule transaction)
            faux = gzip.decompress(export) + b"\nSELECT * FROM table_inexistante;\n"
            with pytest.raises(RuntimeError):
                await sv.restaurer(pg, faux)
            async with base.pool.acquire() as c:
                assert await c.fetchval("SELECT count(*) FROM releve WHERE grandeur='easf01'") == 1
        finally:
            await base.fermer()
    asyncio.run(scenario())


# ---------------------------------------------------------------------- WebDAV


def faux_webdav(fichiers: dict[str, bytes]) -> web.Application:
    async def put(req):
        fichiers[req.match_info["nom"]] = await req.read()
        return web.Response(status=201)

    async def delete(req):
        fichiers.pop(req.match_info["nom"], None)
        return web.Response(status=204)

    async def propfind(req):
        if req.headers.get("Authorization") is None:
            return web.Response(status=401)
        reponses = "".join(f"<d:response><d:href>/dav/{n}</d:href></d:response>" for n in fichiers)
        xml = f'<?xml version="1.0"?><d:multistatus xmlns:d="DAV:"><d:response><d:href>/dav/</d:href></d:response>{reponses}</d:multistatus>'
        return web.Response(status=207, text=xml, content_type="application/xml")

    app = web.Application()
    app.router.add_route("PUT", "/dav/{nom}", put)
    app.router.add_route("DELETE", "/dav/{nom}", delete)
    app.router.add_route("PROPFIND", "/dav/", propfind)
    return app


def test_envoi_webdav_avec_rotation():
    async def scenario():
        fichiers: dict[str, bytes] = {"autre.txt": b"x"}
        serveur = TestServer(faux_webdav(fichiers))
        await serveur.start_server()
        try:
            cfg = sv.ConfigWebdav.depuis({"url": str(serveur.make_url("/dav")), "utilisateur": "u", "mot_de_passe": "p", "garder": 2})
            assert cfg.url.endswith("/dav/")
            assert "écriture et suppression autorisées" in await sv.tester(cfg)
            for k in range(4):
                await sv.envoyer(cfg, sv.nom_fichier(datetime(2026, 12, 1 + k, 3, 0)), b"contenu")
            assert sorted(fichiers) == ["autre.txt", "linky_tic_20261203-0300.sql.gz", "linky_tic_20261204-0300.sql.gz"]
            # Copies de la page Appareils : leur propre rotation, sans chasser les sauvegardes ordinaires
            for k in range(3):
                await sv.envoyer(cfg, sv.nom_fichier(datetime(2026, 12, 5 + k, 3, 0), True), b"contenu")
            assert sorted(fichiers) == ["autre.txt", "linky_tic_20261203-0300.sql.gz", "linky_tic_20261204-0300.sql.gz",
                                        "linky_tic_appareils_20261206-0300.sql.gz", "linky_tic_appareils_20261207-0300.sql.gz"]
            assert await sv.envoyer(cfg, sv.nom_fichier(datetime(2026, 12, 8, 3, 0)), b"contenu") == ["linky_tic_20261203-0300.sql.gz"]
            assert cfg.public()["mot_de_passe"] is True
        finally:
            await serveur.close()
    asyncio.run(scenario())


def test_correction_de_l_index_d_injection(monkeypatch):
    """L'index d'injection (EAIT) se corrige comme les autres : relevés supprimés, production recalculée."""
    from datetime import datetime

    from aiohttp.test_utils import TestClient, TestServer

    from linky_tic.tarifs import PARIS
    from linky_tic.web import application

    async def scenario():
        base = FausseBase()
        s = svc.Service(Config(), base, FauxHA())
        await base.ajouter_releves("eait", [(datetime(2026, 6, 1, 12, tzinfo=PARIS), 4_000_000.0),
                                            (datetime(2026, 6, 2, 12, tzinfo=PARIS), 4_012.0)], "historique")
        s._production_cache = (datetime(2026, 6, 2, tzinfo=PARIS), {"disponible": True})
        async with TestClient(TestServer(application(s))) as c:
            r = await c.post("/api/corrections/supprimer", json={"grandeur": "eait", "debut": "2026-06-01T00:00",
                                                                 "fin": "2026-06-01T23:59", "confirmer": True})
            assert r.status == 200 and (await r.json())["supprimes"] == 1
        assert list(base.r["eait"].values()) == [4_012.0] and s._production_cache is None

    asyncio.run(scenario())
