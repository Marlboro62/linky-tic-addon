"""Copie directe sur un partage CIFS ou NFS. Les protocoles sont essayés sur de vrais serveurs par la CI (test-partages.sh)."""

import asyncio
import time

import pytest

from linky_tic import partages as pt
from linky_tic import sauvegarde as sv
from linky_tic import service as svc
from linky_tic.config import Config

from .test_service import FausseBase, FauxHA


@pytest.mark.parametrize("type_, adresse, attendu", [
    ("cifs", r"\\192.168.1.22\HomeAssistant\Addons\linky_tic", r"\\192.168.1.22\HomeAssistant\Addons\linky_tic"),
    ("cifs", r'"\\NAS\Mon partage\Linky TIC"', r"\\nas\Mon partage\Linky TIC"),
    ("cifs", "smb://nas.local/HomeAssistant/", r"\\nas.local\HomeAssistant"),
    ("cifs", "//nas/x//y/", r"\\nas\x\y"),
    ("nfs", "192.168.1.22:/volume1/HomeAssistant/linky_tic/", "192.168.1.22:/volume1/HomeAssistant/linky_tic"),
    ("nfs", "nfs://omv/export/x", "omv:/export/x"),
])
def test_adresses(type_, adresse, attendu):
    assert pt.normaliser(type_, adresse) == attendu
    assert pt.normaliser(type_, attendu) == attendu


@pytest.mark.parametrize("type_, adresse, message", [
    ("cifs", "http://192.168.1.22:500/HomeAssistant", "WebDAV"),
    ("cifs", "/volume1/HomeAssistant", "Adresse attendue"),
    ("cifs", "HomeAssistant", "Adresse attendue"),
    ("cifs", r"\\nas", "Adresse attendue"),
    ("cifs", r"\\nas\x\..\y", "Adresse attendue"),
    ("cifs", r"\\nas\x\a*b", "Adresse attendue"),
    ("cifs", "", "Adresse attendue"),
    ("nfs", "/volume1/HomeAssistant", "Adresse attendue"),
    ("nfs", "nas:volume1", "Adresse attendue"),
    ("nfs", "nas:/", "Adresse attendue"),
])
def test_adresses_refusees(type_, adresse, message):
    with pytest.raises(ValueError, match=message):
        pt.normaliser(type_, adresse)


class FauxPartage:
    fichiers: dict = {}
    plein = False

    def __init__(self, cfg):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *_):
        pass

    def ecrire(self, nom, contenu):
        self.fichiers[nom] = contenu
        if self.plein:
            raise RuntimeError("Plus de place sur le serveur")

    def renommer(self, a, b):
        self.fichiers[b] = self.fichiers.pop(a)

    def supprimer(self, nom):
        del self.fichiers[nom]

    def lister(self):
        return list(self.fichiers)


@pytest.fixture
def partage(monkeypatch):
    class P(FauxPartage):
        fichiers: dict = {"autre.txt": b""}
    monkeypatch.setattr(pt, "CLIENTS", {"cifs": P, "nfs": P})
    return P


@pytest.mark.parametrize("type_", ["cifs", "nfs"])
def test_copie_et_rotation(partage, type_):
    cfg = sv.config_destination({"type": type_, "adresse": "x", "garder": 2})
    assert "écriture et suppression autorisées (0" in asyncio.run(sv.essayer(cfg, ()))
    for j in range(1, 5):
        sup = asyncio.run(sv.deposer(cfg, (), f"linky_tic_2026010{j}-0300.sql.gz", b"x"))
    assert sup == ["linky_tic_20260102-0300.sql.gz"]
    assert sorted(partage.fichiers) == ["autre.txt", "linky_tic_20260103-0300.sql.gz", "linky_tic_20260104-0300.sql.gz"]
    assert asyncio.run(sv.deposer(cfg, (), "linky_tic_appareils_20260104-0300.sql.gz", b"x")) == []  # autre série, comptée à part
    del partage.fichiers["linky_tic_appareils_20260104-0300.sql.gz"]
    partage.plein = True  # ni fichier partiel, ni ancienne copie supprimée
    with pytest.raises(RuntimeError, match="Plus de place"):
        asyncio.run(sv.deposer(cfg, (), "linky_tic_20260105-0300.sql.gz", b"x"))
    assert len(partage.fichiers) == 3 and "linky_tic_20260103-0300.sql.gz" in partage.fichiers


def test_serveur_muet(partage, monkeypatch):
    monkeypatch.setattr(sv, "DELAI_DOSSIER", 0.05)
    monkeypatch.setattr(partage, "lister", lambda self: time.sleep(0.5) or [])
    with pytest.raises(RuntimeError, match="ne répond plus"):
        asyncio.run(sv.essayer(sv.config_destination({"type": "nfs"}), ()))


def test_enregistrement_et_secret(partage):
    s = svc.Service(Config(), FausseBase(), FauxHA())

    async def scenario():
        d = await s.enregistrer_destination({"type": "cifs", "adresse": "//NAS/x", "utilisateur": "u", "mot_de_passe": "secret", "actif": True})
        assert d["adresse"] == r"\\nas\x" and sv.config_destination(d).public()["mot_de_passe"] is True
        d = await s.enregistrer_destination({"id": d["id"], "adresse": r"\\nas\x\y", "utilisateur": "u", "mot_de_passe": ""})
        assert d["mot_de_passe"] == "secret" and d["type"] == "cifs"
        with pytest.raises(ValueError, match="déjà utilisée"):
            await s.enregistrer_destination({"type": "cifs", "adresse": "smb://nas/x/y", "utilisateur": "u"})

    asyncio.run(scenario())


def test_port_ferme():
    with pytest.raises(RuntimeError, match="introuvable"):
        pt._joindre("nas-absent.invalid", "cifs")
