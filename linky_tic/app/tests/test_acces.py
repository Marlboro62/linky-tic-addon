"""Mot de passe facultatif de l'interface : accès direct protégé, Home Assistant et la sonde de santé jamais bloqués."""

import asyncio
import json
import os
import time

import pytest
import yaml
from aiohttp.test_utils import TestClient, TestServer

from linky_tic import acces as ac
from linky_tic import service as svc
from linky_tic.config import Config
from linky_tic.web import application

from .test_service import FausseBase, FauxHA

MDP = "un bon mot de passe é"


def essai(tmp_path, scenario, autonome=True):
    async def executer():
        s = svc.Service(Config(autonome=autonome, chemin_options=str(tmp_path / "options.json")), FausseBase(), FauxHA())
        async with TestClient(TestServer(application(s))) as c:
            return await scenario(c)

    return asyncio.run(executer())


async def poser(c, nouveau=MDP, **k):
    return await c.post("/api/acces", json={"nouveau": nouveau, **k})


def oublier(c):
    c.session.cookie_jar.clear()


def test_sans_mot_de_passe_rien_ne_change(tmp_path):
    async def scenario(c):
        assert (await c.get("/api/reglages")).status == 200 and "f-acces" in await (await c.get("/")).text()
        assert (await (await c.get("/api/acces")).json())["actif"] is False
        assert "headers:" not in (await (await c.get("/api/capteurs")).json())["yaml"]

    essai(tmp_path, scenario)
    assert not (tmp_path / "acces.json").exists()


def test_connexion(tmp_path):
    async def scenario(c):
        r = await poser(c)
        assert r.status == 200 and "HttpOnly" in r.headers["Set-Cookie"] and "SameSite=Lax" in r.headers["Set-Cookie"]
        assert (await c.get("/api/reglages")).status == 200  # celui qui le pose reste connecté
        oublier(c)
        r = await c.get("/")
        assert r.status == 401 and "Se connecter" in await r.text()
        for methode, chemin in (("GET", "/api/etat"), ("GET", "/api/base/export"), ("POST", "/api/base/restaurer"), ("POST", "/api/acces"),
                                ("GET", "/app.js"), ("GET", "/api/capteurs/valeurs"), ("GET", "/inconnu/x"), ("DELETE", "/api/prix/2026-01-01")):
            assert (await c.request(methode, chemin)).status == 401, chemin
        assert (await c.get("/api/sante")).status == 200
        assert (await c.post("/api/connexion", json={"mot_de_passe": "faux"})).status == 403
        assert (await c.post("/api/connexion", json={"mot_de_passe": MDP})).status == 200
        assert (await c.get("/api/reglages")).status == 200
        await c.post("/api/deconnexion", json={})
        assert (await c.get("/api/reglages")).status == 401

    essai(tmp_path, scenario)
    brut = (tmp_path / "acces.json").read_text(encoding="utf-8")
    assert MDP not in brut and set(json.loads(brut)) == {"sel", "empreinte", "cle", "jeton"}
    if os.name == "posix":
        assert (tmp_path / "acces.json").stat().st_mode & 0o777 == 0o600


def test_toutes_les_routes_sont_fermees(tmp_path):
    async def scenario(c):
        await poser(c)
        oublier(c)
        ouvertes = set()
        for route in c.app.router.routes():
            chemin = route.resource.canonical
            r = await c.request(route.method, chemin.replace("{", "").replace("}", ""))
            if r.status != 401:
                ouvertes.add(chemin)
        assert ouvertes == {"/api/sante", "/api/connexion"}

    essai(tmp_path, scenario)


def test_faux_ingress_et_faux_cookies(tmp_path):
    async def scenario(c):
        await poser(c)
        nom = next(iter(c.session.cookie_jar)).key
        oublier(c)
        for h in ({"X-Ingress-Path": "/x"}, {"X-Remote-User-Id": "admin"}, {"X-Forwarded-For": "172.30.32.2"}, {"Authorization": "Bearer "},
                  {"Cookie": f"{nom}=99999999999.abc"}, {"Cookie": f"{nom}=99999999999."}, {"Cookie": f"{nom}=."}, {"Cookie": f"{nom}=é.é"}):
            assert (await c.get("/api/etat", headers=h)).status == 401, h

    for autonome in (True, False):
        essai(tmp_path, scenario, autonome)
        (tmp_path / "acces.json").unlink()


def test_session_expiree(tmp_path, monkeypatch):
    async def scenario(c):
        await poser(c)
        vrai = time.time
        monkeypatch.setattr(ac.time, "time", lambda: vrai() + ac.DUREE_SESSION + 5)
        assert (await c.get("/api/etat")).status == 401

    essai(tmp_path, scenario)


def test_depuis_home_assistant(tmp_path, monkeypatch):
    """L'ingress n'est jamais bloqué, et un mot de passe oublié s'y change sans l'ancien ; hors add-on, l'adresse ne suffit pas."""
    async def scenario(c):
        h = {"X-Remote-User-Id": "patron", "X-Remote-User-Groups": "system-admin"}
        assert (await poser(c)).status == 200
        oublier(c)
        monkeypatch.setattr(ac, "SUPERVISOR", "127.0.0.1")
        assert (await c.get("/api/reglages", headers=h)).status == 200
        r = await c.post("/api/acces", json={"nouveau": "un autre mot de passe"}, headers=h)
        assert r.status == 200 and "Set-Cookie" not in r.headers
        refus = await c.post("/api/acces", json={"nouveau": ""}, headers={"X-Remote-User-Id": "enfant"})
        assert refus.status == 403  # non-administrateur

    essai(tmp_path, scenario, autonome=False)

    async def conteneur(c):
        assert (await c.get("/api/reglages")).status == 401

    essai(tmp_path, conteneur, autonome=True)


def test_changer_et_retirer(tmp_path):
    async def scenario(c):
        assert (await poser(c, "court")).status == 400 and (await poser(c, None)).status == 400
        await poser(c)
        jeton = json.loads((tmp_path / "acces.json").read_text())["jeton"]
        ancien = {k.key: k.value for k in c.session.cookie_jar}
        assert (await poser(c, "un autre mot de passe")).status == 403  # l'actuel est demandé, même connecté
        assert (await poser(c, "un autre mot de passe", actuel=MDP)).status == 200
        assert json.loads((tmp_path / "acces.json").read_text())["jeton"] == jeton
        oublier(c)
        assert (await c.get("/api/etat", cookies=ancien)).status == 401  # autres navigateurs déconnectés
        oublier(c)
        await c.post("/api/connexion", json={"mot_de_passe": "un autre mot de passe"})
        assert (await poser(c, "", actuel="un autre mot de passe")).status == 200
        oublier(c)
        assert (await c.get("/api/reglages")).status == 200

    essai(tmp_path, scenario)
    assert not (tmp_path / "acces.json").exists()


def test_trop_d_essais(tmp_path, monkeypatch):
    async def scenario(c):
        await poser(c)
        oublier(c)
        codes = [(await c.post("/api/connexion", json={"mot_de_passe": "faux"})).status for _ in range(6)]
        assert codes == [403] * 5 + [429]
        assert (await c.post("/api/connexion", json={"mot_de_passe": MDP})).status == 429  # même le bon attend
        monkeypatch.setattr(ac, "ATTENTE", 0)
        assert (await c.post("/api/connexion", json={"mot_de_passe": MDP})).status == 200

    essai(tmp_path, scenario)


@pytest.mark.parametrize("corps", [b"", b"[]", b"{", b"x" * 5000, b'{"mot_de_passe": 5}'])
def test_corps_invalide(tmp_path, corps):
    async def scenario(c):
        await poser(c)
        oublier(c)
        assert (await c.post("/api/connexion", data=corps, headers={"Content-Type": "application/json"})).status in (400, 403)

    essai(tmp_path, scenario)


def test_capteurs_yaml(tmp_path):
    async def scenario(c):
        await poser(c)
        texte = yaml.safe_load((await (await c.get("/api/capteurs")).json())["yaml"])["rest"][0]
        oublier(c)
        h = texte["headers"]
        assert (await c.get("/api/capteurs/valeurs", headers=h)).status == 200
        assert (await c.get("/api/reglages", headers=h)).status == 401  # la clé n'ouvre rien d'autre

    essai(tmp_path, scenario)


def test_fichier_illisible_ferme_l_acces(tmp_path):
    (tmp_path / "acces.json").write_text("{}")

    async def scenario(c):
        assert (await c.get("/api/etat")).status == 401 and (await c.get("/api/sante")).status == 200
        assert (await c.post("/api/connexion", json={"mot_de_passe": ""})).status == 403

    essai(tmp_path, scenario)


def test_garde_apres_redemarrage(tmp_path):
    essai(tmp_path, poser)

    async def scenario(c):
        assert (await c.get("/api/etat")).status == 401
        assert (await c.post("/api/connexion", json={"mot_de_passe": MDP})).status == 200

    essai(tmp_path, scenario)
