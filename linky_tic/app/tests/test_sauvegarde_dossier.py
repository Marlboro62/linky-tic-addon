"""Copie de la base dans un dossier : partage CIFS ou NFS monté par Home Assistant ou par l'hôte, ou disque local."""

import asyncio
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from linky_tic import sauvegarde as sv
from linky_tic import service as svc
from linky_tic.config import Config
from linky_tic.tarifs import PARIS

from .test_service import FausseBase, FauxHA

MOUNTINFO = r"""22 1 8:1 / / rw - ext4 /dev/sda1 rw
30 22 8:8 /share /share rw master:1 - ext4 /dev/sda8 rw
31 30 0:50 / /share/NAS rw master:2 - cifs //192.168.1.22/HomeAssistant rw
32 30 0:51 / /share/Mon\040NAS rw - nfs4 192.168.1.22:/volume1/x rw
33 22 8:9 / /mnt/usb rw - ext4 /dev/sdb1 rw
"""


@pytest.fixture
def systeme(monkeypatch):
    lire = Path.read_text
    monkeypatch.setattr(Path, "read_text", lambda self, *a, **k: MOUNTINFO if self.name == "mountinfo" else lire(self, *a, **k))


@pytest.mark.parametrize("chemin, racines, bon", [
    ("/share/NAS/linky_tic", sv.RACINES_ADDON, True),
    ("/share", sv.RACINES_ADDON, False),
    ("/share/../data/postgres", sv.RACINES_ADDON, False),
    ("/shareX/nas", sv.RACINES_ADDON, False),
    ("/mnt/nas", sv.RACINES_ADDON, False),
    ("/mnt/nas", sv.RACINES_CONTENEUR, True),
    ("/data/postgres", sv.RACINES_CONTENEUR, False),
    ("share/nas", sv.RACINES_ADDON, False),
])
def test_chemins_autorises(chemin, racines, bon):
    if bon:
        assert sv.valider_chemin(chemin, racines) == chemin
    else:
        with pytest.raises(ValueError):
            sv.valider_chemin(chemin, racines)


def test_montages(systeme):
    assert sv.type_montage("/share/NAS/linky_tic") == "cifs"
    assert sv.type_montage("/share/Mon NAS") == "nfs4"
    assert sv.type_montage("/share/NASX") == "ext4"  # partage non monté : disque de Home Assistant
    assert sv.partages(sv.RACINES_ADDON) == [{"chemin": "/share/NAS", "type": "cifs"}, {"chemin": "/share/Mon NAS", "type": "nfs4"}]


def test_support(systeme):
    assert sv.support("/share/NAS/l", sv.RACINES_ADDON) == "reseau"
    assert sv.support("/share/absent/l", sv.RACINES_ADDON) == "local"  # dossier ordinaire du disque de Home Assistant
    assert sv.support("/mnt/usb/l", sv.RACINES_CONTENEUR) == "disque"
    assert sv.support("/mnt/ailleurs", sv.RACINES_CONTENEUR) == "local"


def test_partage_non_monte_refuse(systeme, monkeypatch):
    monkeypatch.setattr(Path, "mkdir", lambda *a, **k: pytest.fail("rien ne doit être créé"))
    with pytest.raises(RuntimeError, match="Aucun partage réseau monté"):
        asyncio.run(sv.copier_dossier(sv.ConfigDossier(chemin="/share/absent/linky"), sv.RACINES_ADDON, "x", b""))


@pytest.fixture
def dossier(monkeypatch, tmp_path):
    """Dossier réel à la place du chemin /share/… (les tests tournent aussi sous Windows)."""
    monkeypatch.setattr(sv, "_preparer_dossier", lambda cfg, racines: tmp_path)
    return tmp_path


def test_copie_et_rotation(dossier):
    (dossier / "autre.txt").write_bytes(b"x")
    cfg = sv.ConfigDossier.depuis({"chemin": "/share/NAS/l", "garder": "2", "frequence_h": "abc"})
    assert cfg.garder == 2 and cfg.frequence_h == 24 and cfg.exiger_reseau
    assert "écriture et suppression autorisées (0" in asyncio.run(sv.tester_dossier(cfg, sv.RACINES_ADDON))
    for k in range(4):
        sup = asyncio.run(sv.copier_dossier(cfg, sv.RACINES_ADDON, sv.nom_fichier(datetime(2026, 12, 1 + k, 3)), b"contenu"))
    assert sup == ["linky_tic_20261202-0300.sql.gz"]
    assert sorted(f.name for f in dossier.iterdir()) == ["autre.txt", "linky_tic_20261203-0300.sql.gz", "linky_tic_20261204-0300.sql.gz"]
    assert asyncio.run(sv.copier_dossier(cfg, sv.RACINES_ADDON, sv.nom_fichier(datetime(2026, 12, 5, 3), True), b"contenu")) == []
    assert len(list(dossier.iterdir())) == 4  # la copie de la page Appareils ne chasse pas les autres


def test_copie_interrompue(dossier, monkeypatch):
    """Disque plein : ni fichier partiel, ni suppression des anciennes copies."""
    ancien = dossier / "linky_tic_20261201-0300.sql.gz"
    ancien.write_bytes(b"bon")

    def plein(_):
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(sv.os, "fsync", plein)
    with pytest.raises(RuntimeError, match="No space left"):
        asyncio.run(sv.copier_dossier(sv.ConfigDossier(chemin="/share/NAS/l", garder=1), sv.RACINES_ADDON, "linky_tic_20261202-0300.sql.gz", b"x"))
    assert [f.name for f in dossier.iterdir()] == [ancien.name]


@pytest.fixture
def service(monkeypatch):
    s = svc.Service(Config(), FausseBase(), FauxHA())
    s.exports = 0
    s.heure = datetime(2026, 12, 18, 12, tzinfo=PARIS)
    s.envois = []
    monkeypatch.setattr(svc, "maintenant", lambda: s.heure)

    async def exporter():
        s.exports += 1
        return b"base"

    async def deposer(cfg, racines, nom, contenu):
        s.envois.append(sv.adresse(cfg))
        if "panne" in sv.adresse(cfg):
            raise RuntimeError("HTTP 405")
        return []

    monkeypatch.setattr(s, "exporter_base", exporter)
    monkeypatch.setattr(sv, "deposer", deposer)
    return s


def test_destinations_en_meme_temps(service):
    """Un seul export pour toutes ; une panne ne gêne pas les autres ; chacune suit sa fréquence."""
    s = service

    async def scenario():
        for d in ({"type": "dossier", "nom": "Synology", "chemin": "/share/NAS/l", "actif": True},
                  {"type": "dossier", "nom": "OMV", "chemin": "/share/OMV/l", "actif": True, "frequence_h": 6},
                  {"type": "webdav", "nom": "Cloud", "url": "https://panne", "actif": True},
                  {"type": "dossier", "nom": "Pause", "chemin": "/share/PC/l", "actif": False}):
            await s.enregistrer_destination(d)
        r = await s.sauvegarder_vers(await s.sauvegardes_dues())
        assert s.exports == 1 and len(s.envois) == 3
        assert [(x["nom"], x["ok"]) for x in r] == [("Synology", True), ("OMV", True), ("Cloud", False)]
        assert r[0]["support"] == "local" and "disque local" in s.journal[0]["message"]  # aucun montage ici
        etats = {d["nom"]: d for d in await s.destinations()}
        assert etats["Cloud"]["erreur"] == "HTTP 405" and etats["Cloud"]["dernier"] is None
        assert etats["Synology"]["erreur"] is None and etats["OMV"]["dernier"]["taille"] == 4
        assert [d["nom"] for d in await s.sauvegardes_dues()] == ["Cloud"]  # seule la panne est retentée
        s.heure += timedelta(hours=6)
        assert [d["nom"] for d in await s.sauvegardes_dues()] == ["OMV", "Cloud"]
        s.heure += timedelta(hours=18)
        assert [d["nom"] for d in await s.sauvegardes_dues()] == ["Synology", "OMV", "Cloud"]
        assert [x["nom"] for x in await s.sauvegarder(etats["Pause"]["id"])] == ["Pause"]  # à la main, même en pause

    asyncio.run(scenario())


def test_reprise_du_webdav_existant(service):
    s = service

    async def scenario():
        assert await s.destinations() == []
        await s.base.ecrire_etat("sauvegarde_externe", {"url": "https://nas/", "utilisateur": "u", "mot_de_passe": "secret", "actif": True,
                                                        "frequence_h": 12, "garder": 3, "dernier": {"le": s.heure.isoformat()}})
        (d,) = await s.destinations()
        assert (d["type"], d["mot_de_passe"], d["frequence_h"]) == ("webdav", "secret", 12)
        assert await s.sauvegardes_dues() == []
        d = await s.enregistrer_destination({"id": d["id"], "nom": "Nextcloud", "url": "https://nas", "utilisateur": "u", "mot_de_passe": ""})
        assert d["mot_de_passe"] == "secret" and d["dernier"] and len(await s.destinations()) == 1
        await s.supprimer_destination(d["id"])
        assert await s.destinations() == []  # l'ancien réglage ne revient pas

    asyncio.run(scenario())


@pytest.mark.parametrize("donnees, message", [
    ({"type": "dossier", "chemin": "/mnt/nas"}, "/share/"),
    ({"type": "dossier", "chemin": ""}, "/share/"),
    ({"type": "dossier", "chemin": "/share/NAS/l/"}, "déjà utilisée"),
    ({"type": "webdav", "url": "nas"}, "WebDAV"),
    ({"type": "ftp"}, "inconnu"),
    ({"id": "absente", "type": "dossier", "chemin": "/share/x"}, "inconnue"),
])
def test_destination_refusee(service, donnees, message):
    async def scenario():
        await service.enregistrer_destination({"type": "dossier", "chemin": "/share/NAS/l"})
        with pytest.raises(ValueError, match=message):
            await service.enregistrer_destination(donnees)
        assert len(await service.destinations()) == 1

    asyncio.run(scenario())


def test_api_sans_mot_de_passe(service):
    from aiohttp.test_utils import TestClient, TestServer

    from linky_tic.web import application

    async def scenario():
        async with TestClient(TestServer(application(service))) as c:
            r = await c.post("/api/sauvegardes", json={"type": "webdav", "url": "https://nas", "mot_de_passe": "secret", "actif": True})
            ident = (await r.json())["id"]
            texte = await (await c.get("/api/sauvegardes")).text()
            assert "secret" not in texte and ident in texte
            assert (await (await c.post("/api/sauvegardes/envoyer")).json())["resultats"][0]["ok"] is True
            # Depuis la page Appareils : autre nom, et la sauvegarde automatique suivante n'est pas retardée
            avant = (await service.destinations())[0]["dernier"]
            service.heure += timedelta(hours=1)
            r = await (await c.post(f"/api/sauvegardes/{ident}/envoyer?appareils=1")).json()
            assert r["resultats"][0]["ok"] and (await service.destinations())[0]["dernier"] == avant
            for suite, debut in (("?appareils=1", "linky_tic_appareils_20"), ("", "linky_tic_20")):
                r = await c.get("/api/base/export" + suite)
                assert f'filename="{debut}' in r.headers["Content-Disposition"]
            assert (await c.delete(f"/api/sauvegardes/{ident}")).status == 200
            assert (await c.post("/api/sauvegardes/envoyer")).status == 400  # plus aucune destination active

    asyncio.run(scenario())
