"""Export, restauration et envoi externe de la base.

- Export : `pg_dump` en SQL compressé (.sql.gz), lisible et restaurable partout (psql), à garder sur un PC.
- Restauration : le même fichier, rejoué par `psql` en une seule transaction (tout ou rien). Avant de restaurer,
  la base actuelle est exportée dans /data/sauvegardes (la dernière copie seulement).
- Envoi externe : dépôt du fichier par WebDAV (Synology « WebDAV Server », Nextcloud, ownCloud, Box, pCloud…),
  avec rotation des N dernières copies. Google Drive, OneDrive et un NAS en SMB ou NFS sont déjà gérés par les
  sauvegardes de Home Assistant, qui contiennent la base de l'add-on.
"""

from __future__ import annotations

import asyncio
import base64
import gzip
import os
import shutil
import subprocess
import xml.etree.ElementTree as ET
from collections.abc import Mapping
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urljoin

import aiohttp

PREFIXE = "linky_tic_"
SUFFIXE = ".sql.gz"


def binaire(nom: str) -> str:
    """pg_dump ou psql : dossier PG_BIN (add-on, PostgreSQL portable), sinon le PATH."""
    dossier = os.environ.get("LINKY_TIC_PG_BIN") or os.environ.get("PG_BIN")
    if dossier:
        for candidat in (Path(dossier) / nom, Path(dossier) / f"{nom}.exe"):
            if candidat.exists():
                return str(candidat)
    trouve = shutil.which(nom)
    if not trouve:
        raise RuntimeError(f"{nom} introuvable (PostgreSQL client)")
    return trouve


async def _executer(args: list[str], entree: bytes | None = None) -> bytes:
    """Commande externe lancée dans un fil d'exécution : fonctionne avec toutes les boucles asyncio (y compris la boucle
    « selector » de Windows, nécessaire au client MQTT, qui ne sait pas lancer de sous-processus)."""
    p = await asyncio.to_thread(subprocess.run, args, input=entree, capture_output=True)
    if p.returncode:
        erreurs = p.stderr.decode("utf-8", "replace").strip()
        raise RuntimeError(erreurs.splitlines()[-1] if erreurs else f"code {p.returncode}")
    return p.stdout


async def exporter(dsn: str) -> bytes:
    """Toute la base, schéma et données, en SQL compressé (les tables sont recréées à la restauration)."""
    sql = await _executer([binaire("pg_dump"), "--no-owner", "--no-privileges", "--clean", "--if-exists",
                           "--encoding=UTF8", "-d", dsn])
    return gzip.compress(sql, compresslevel=6)


def verifier_fichier(contenu: bytes) -> bytes:
    """Contenu SQL d'un export Linky TIC (.sql.gz ou .sql), sinon ValueError."""
    try:
        sql = gzip.decompress(contenu) if contenu[:2] == b"\x1f\x8b" else contenu
    except OSError as e:
        raise ValueError(f"Fichier compressé illisible : {e}") from None
    debut = sql[:20000].decode("utf-8", "replace")
    if "PostgreSQL database dump" not in debut or "releve" not in sql.decode("utf-8", "replace"):
        raise ValueError("Ce fichier n'est pas un export de la base Linky TIC (.sql.gz)")
    return sql


async def restaurer(dsn: str, contenu: bytes) -> None:
    """Rejoue un export dans la base, en une seule transaction : en cas d'erreur, rien n'est modifié."""
    sql = verifier_fichier(contenu)
    await _executer([binaire("psql"), "-q", "-v", "ON_ERROR_STOP=1", "--single-transaction", "-d", dsn], entree=sql)


def nom_fichier(instant: datetime) -> str:
    return f"{PREFIXE}{instant:%Y%m%d-%H%M}{SUFFIXE}"


# ---------------------------------------------------------------------- envoi WebDAV


@dataclass
class ConfigWebdav:
    actif: bool = False
    url: str = ""  # dossier WebDAV, par exemple https://nas.local:5006/sauvegardes/linky_tic/
    utilisateur: str = ""
    mot_de_passe: str = ""
    frequence_h: int = 24
    garder: int = 7
    verifier_ssl: bool = True  # décocher pour un NAS au certificat auto-signé

    @classmethod
    def depuis(cls, d: Mapping[str, Any] | None) -> ConfigWebdav:
        d = dict(d or {})
        c = cls()
        for k in ("url", "utilisateur", "mot_de_passe"):
            if d.get(k) is not None:
                setattr(c, k, str(d[k]).strip())
        c.actif = bool(d.get("actif", False))
        c.verifier_ssl = bool(d.get("verifier_ssl", True))
        for k, mini, maxi in (("frequence_h", 1, 24 * 30), ("garder", 1, 365)):
            try:
                setattr(c, k, max(mini, min(maxi, int(d.get(k) or getattr(c, k)))))
            except (TypeError, ValueError):
                pass
        if c.url and not c.url.endswith("/"):
            c.url += "/"
        return c

    def public(self) -> dict[str, Any]:
        d = asdict(self)
        d["mot_de_passe"] = bool(self.mot_de_passe)
        return d


def _session(cfg: ConfigWebdav) -> aiohttp.ClientSession:
    jeton = base64.b64encode(f"{cfg.utilisateur}:{cfg.mot_de_passe}".encode()).decode()
    entetes = {"Authorization": f"Basic {jeton}"} if cfg.utilisateur else {}
    return aiohttp.ClientSession(headers=entetes, timeout=aiohttp.ClientTimeout(total=300),
                                 connector=aiohttp.TCPConnector(ssl=None if cfg.verifier_ssl else False))


async def _verifier(r: aiohttp.ClientResponse, quoi: str) -> None:
    if r.status >= 300:
        raise RuntimeError(f"{quoi} : HTTP {r.status} {r.reason}")


async def lister(cfg: ConfigWebdav) -> list[str]:
    """Noms des exports Linky TIC présents dans le dossier WebDAV, du plus ancien au plus récent."""
    async with _session(cfg) as s, s.request("PROPFIND", cfg.url, headers={"Depth": "1"}) as r:
        await _verifier(r, "Lecture du dossier")
        texte = await r.text()
    noms = []
    for href in ET.fromstring(texte).iter("{DAV:}href"):
        nom = unquote((href.text or "").rstrip("/").rsplit("/", 1)[-1])
        if nom.startswith(PREFIXE) and nom.endswith(SUFFIXE):
            noms.append(nom)
    return sorted(set(noms))


async def envoyer(cfg: ConfigWebdav, nom: str, contenu: bytes) -> list[str]:
    """Dépose le fichier, puis ne garde que les `garder` exports les plus récents. Retour : fichiers supprimés."""
    async with _session(cfg) as s:
        async with s.put(urljoin(cfg.url, nom), data=contenu, headers={"Content-Type": "application/gzip"}) as r:
            await _verifier(r, "Envoi")
    supprimes = []
    noms = await lister(cfg)
    for ancien in noms[: max(0, len(noms) - cfg.garder)]:
        async with _session(cfg) as s, s.delete(urljoin(cfg.url, ancien)) as r:
            await _verifier(r, f"Suppression de {ancien}")
        supprimes.append(ancien)
    return supprimes


async def tester(cfg: ConfigWebdav) -> str:
    """Écrit puis efface un petit fichier : droits d'écriture et de suppression vérifiés."""
    if not cfg.url:
        raise RuntimeError("Adresse WebDAV manquante")
    nom = f"{PREFIXE}test.txt"
    async with _session(cfg) as s:
        async with s.put(urljoin(cfg.url, nom), data=b"Linky TIC : test d'ecriture\n") as r:
            await _verifier(r, "Écriture")
        async with s.delete(urljoin(cfg.url, nom)) as r:
            await _verifier(r, "Suppression")
    n = len(await lister(cfg))
    return f"Connexion réussie : écriture et suppression autorisées ({n} sauvegarde(s) déjà présente(s))"
