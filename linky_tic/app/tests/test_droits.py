"""Lecture seule pour les utilisateurs de Home Assistant qui ne sont pas administrateurs."""

import asyncio

import pytest
from aiohttp.test_utils import TestClient, TestServer

from linky_tic import service as svc
from linky_tic.config import Config
from linky_tic.droits import CONSULTATION
from linky_tic.web import application

from .test_service import FausseBase, FauxHA

UTILISATEURS = [
    {"id": "patron", "is_owner": True, "is_active": True, "group_ids": []},
    {"id": "admin", "is_owner": False, "is_active": True, "group_ids": ["system-admin"]},
    {"id": "enfant", "is_owner": False, "is_active": True, "group_ids": ["system-users"]},
    {"id": "ancien", "is_owner": False, "is_active": False, "group_ids": ["system-admin"]},
]


def ingress(ident=None, groupes=None):
    h = {"X-Ingress-Path": "/api/hassio_ingress/x"}
    if ident:
        h["X-Remote-User-Id"] = ident
    if groupes:
        h["X-Remote-User-Groups"] = groupes
    return h


def statut(entetes, methode="POST", chemin="/api/reglages", liste=UTILISATEURS, autonome=False):
    """Statut et corps d'une requête ; liste=None : Home Assistant ne répond pas."""
    s = svc.Service(Config(), FausseBase(), FauxHA())
    s.cfg.autonome = autonome
    appels = []

    async def commande(type_, **_):
        appels.append(type_)
        if liste is None:
            raise ConnectionError
        return liste

    s.ha.commande = commande

    async def scenario():
        async with TestClient(TestServer(application(s))) as c:
            r = await c.request(methode, chemin, headers=entetes, json={"debut_periode": "13/10"} if methode == "POST" else None)
            return r.status, await r.text()

    return asyncio.run(scenario())


@pytest.mark.parametrize("entetes, liste, attendu", [
    (ingress("patron"), UTILISATEURS, 200),
    (ingress("admin"), UTILISATEURS, 200),
    (ingress("enfant"), UTILISATEURS, 403),
    (ingress("ancien"), UTILISATEURS, 403),
    (ingress("enfant", "system-admin"), UTILISATEURS, 403),  # la liste de Home Assistant prime sur l'en-tête
    (ingress("admin", "system-users,system-admin"), None, 200),  # liste indisponible : groupes du Supervisor
    (ingress("enfant", "system-users"), None, 403),
    (ingress("admin"), None, 403),  # rôle inconnu
    (ingress(), UTILISATEURS, 403),  # ingress sans utilisateur
    ([("X-Remote-User-Id", "enfant"), ("X-Remote-User-Id", "admin")], UTILISATEURS, 403),  # en-tête ajouté
    ({}, UTILISATEURS, 200),  # port direct
])
def test_modification(entetes, liste, attendu):
    assert statut(entetes, liste=liste)[0] == attendu


def test_conteneur_autonome():
    assert statut(ingress("enfant"), autonome=True)[0] == 200


@pytest.mark.parametrize("chemin", ["/api/configuration", "/api/notifications", "/api/mqtt", "/api/exports", "/api/sauvegardes",
                                    "/api/base/export", "/api/corrections/releves", "/api/contribution/prompt"])
def test_lectures_reservees(chemin):
    assert statut(ingress("enfant"), "GET", chemin)[0] == 403


@pytest.mark.parametrize("chemin", ["/", "/app.js", "/api/sante", "/api/jours", "/api/prix", "/api/reglages"])
def test_consultation(chemin):
    assert statut(ingress("enfant"), "GET", chemin)[0] == 200


def test_toute_ecriture_refusee():
    """Chaque route de modification, y compris les suppressions, est refusée avant d'atteindre son traitement."""
    s = svc.Service(Config(), FausseBase(), FauxHA())

    async def scenario():
        app = application(s)
        async with TestClient(TestServer(app)) as c:
            routes = [(r.method, r.resource.canonical) for r in app.router.routes() if r.method not in ("GET", "HEAD")]
            return [(m, p, (await c.request(m, p.replace("{", "").replace("}", ""), headers=ingress("enfant"))).status) for m, p in routes]

    resultats = asyncio.run(scenario())
    assert len(resultats) > 25 and all(st == 403 for *_, st in resultats)


def test_routes_de_consultation_existantes():
    app = application(svc.Service(Config(), FausseBase(), FauxHA()))
    assert CONSULTATION <= {r.resource.canonical for r in app.router.routes()}


def test_etat_sans_journal(monkeypatch):
    async def compter(self):
        return {}

    async def lire_etat(self, cle, defaut=None):
        return defaut

    monkeypatch.setattr(FausseBase, "compter", compter, raising=False)
    monkeypatch.setattr(FausseBase, "lire_etat", lire_etat, raising=False)
    import json
    code, corps = statut(ingress("enfant"), "GET", "/api/etat")
    d = json.loads(corps)
    assert code == 200 and d["lecture_seule"] is True and d["journal"] == [] and d["source_etat"] is None
    assert json.loads(statut(ingress("admin"), "GET", "/api/etat")[1])["lecture_seule"] is False
