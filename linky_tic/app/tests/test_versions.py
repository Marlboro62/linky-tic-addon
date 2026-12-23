"""Retard de version : comparaison avec les versions publiées sur GitHub."""
import asyncio

import pytest

from linky_tic import __version__, versions
from linky_tic import service as svc
from linky_tic.config import Config

from .test_service import FausseBase, FauxHA

PUBLIEES = ["2.2.0-beta13", "2.1.2", "2.2.0-beta12", "2.1.1", "2.2.0-beta9", "2.1.0", "2.0.4"]


@pytest.mark.parametrize("actuelle, publiees, attendu", [
    ("2.1.2", PUBLIEES, ("2.1.2", 0)),  # les bêtas ne comptent pas pour la stable
    ("2.1.1", PUBLIEES, ("2.1.2", 1)),
    ("2.0.4", PUBLIEES, ("2.1.2", 3)),
    ("2.1.3", PUBLIEES, ("2.1.3", 0)),  # installée avant que la liste soit relue
    ("2.2.0-beta9", PUBLIEES, ("2.2.0-beta13", 2)),
    ("2.2.0-beta13", [*PUBLIEES, "2.2.0"], ("2.2.0", 1)),
    ("2.10.0", ["2.9.0", "2.10.0", "2.10.1"], ("2.10.1", 1)),
])
def test_retard(actuelle, publiees, attendu):
    r = versions.retard(actuelle, publiees)
    assert (r["derniere"], r["retard"]) == attendu


def test_inconnu():
    assert versions.retard("2.1.2", []) is None and versions.retard("dev", PUBLIEES) is None


def test_lecture_des_publications():
    assert versions.lire([{"tag_name": "v2.1.2"}, {"tag_name": "v2.2.0", "draft": True}, {"tag_name": "essai"}, {"tag_name": None}]) == ["2.1.2"]


def test_service_sans_internet_puis_avec(monkeypatch):
    s, attentes, reponses = svc.Service(Config(), FausseBase(), FauxHA()), [], [OSError("pas d'Internet"), [__version__, "99.0.0"]]

    async def telecharger():
        r = reponses.pop(0)
        if isinstance(r, Exception):
            raise r
        return r

    async def dormir(n):
        attentes.append((n, s.resume_instantane()["maj"]))
        if not reponses:
            raise asyncio.CancelledError

    monkeypatch.setattr(versions, "telecharger", telecharger)
    monkeypatch.setattr(svc.asyncio, "sleep", dormir)
    with pytest.raises(asyncio.CancelledError):
        asyncio.run(s.boucle_versions())
    assert attentes == [(3600, None), (6 * 3600, {"derniere": "99.0.0", "retard": 1})]
    assert not s.journal  # simple indication : jamais d'alerte dans le journal
