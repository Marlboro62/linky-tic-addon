"""Export, restauration et envoi externe de la base.

- Export : `pg_dump` en SQL compressé (.sql.gz), lisible et restaurable partout (psql), à garder sur un PC.
- Restauration : le même fichier, rejoué par `psql` en une seule transaction (tout ou rien). Avant de restaurer,
  la base actuelle est exportée dans /data/sauvegardes (la dernière copie seulement).
- Envoi externe : dépôt du fichier par WebDAV (Synology « WebDAV Server », Nextcloud, ownCloud, Box, pCloud…),
  avec rotation des N dernières copies.
- Copie directe sur un partage CIFS ou NFS, sans montage : voir partages.py.
- Copie dans un dossier : partage CIFS/SMB ou NFS, ou disque USB, monté par Home Assistant (dans /share) ou par l'hôte
  Proxmox. L'add-on ne monte rien lui-même : il lui faudrait des droits système étendus.
"""

from __future__ import annotations

import asyncio
import base64
import gzip
import os
import shutil
import subprocess
import threading
import xml.etree.ElementTree as ET
from collections.abc import Callable, Mapping
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path, PurePosixPath
from typing import Any
from urllib.parse import unquote, urljoin

import aiohttp

from . import partages as pt

PREFIXE = "linky_tic_"
PREFIXE_APPAREILS = "linky_tic_appareils_"  # même export, demandé depuis la page Appareils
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


def nom_fichier(instant: datetime, appareils: bool = False) -> str:
    return f"{PREFIXE_APPAREILS if appareils else PREFIXE}{instant:%Y%m%d-%H%M}{SUFFIXE}"


def est_export(nom: str) -> bool:
    return nom.startswith(PREFIXE) and nom.endswith(SUFFIXE)


def meme_serie(nom: str) -> Callable[[str], bool]:
    """Exports de la même série que `nom`. Celles de la page Appareils et les sauvegardes ordinaires ne se chassent pas."""
    appareils = nom.startswith(PREFIXE_APPAREILS)
    return lambda autre: est_export(autre) and autre.startswith(PREFIXE_APPAREILS) == appareils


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
    if r.status in (405, 501):
        raise RuntimeError(f"{quoi} : HTTP {r.status} {r.reason}. Cette adresse n'est pas un serveur WebDAV : vérifiez le port "
                           "(Synology : 5006 en HTTPS ou 5005 en HTTP, avec le paquet WebDAV Server)")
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
        if est_export(nom):
            noms.append(nom)
    return sorted(set(noms))


async def envoyer(cfg: ConfigWebdav, nom: str, contenu: bytes) -> list[str]:
    """Dépose le fichier, puis ne garde que les `garder` exports les plus récents. Retour : fichiers supprimés."""
    async with _session(cfg) as s:
        async with s.put(urljoin(cfg.url, nom), data=contenu, headers={"Content-Type": "application/gzip"}) as r:
            await _verifier(r, "Envoi")
    supprimes = []
    noms = list(filter(meme_serie(nom), await lister(cfg)))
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


# ---------------------------------------------------------------------- copie dans un dossier (CIFS, NFS, disque)

RACINES_ADDON = ("/share",)
RACINES_CONTENEUR = ("/mnt", "/media", "/srv", "/share")
DELAI_DOSSIER = 300  # secondes : un partage NFS injoignable bloque les accès sans jamais répondre
_RESEAU = ("cifs", "smb3", "smbfs", "nfs", "nfs4", "9p", "virtiofs", "davfs", "ceph", "glusterfs")


@dataclass
class ConfigDossier:
    actif: bool = False
    chemin: str = ""  # par exemple /share/NAS/linky_tic
    frequence_h: int = 24
    garder: int = 7
    exiger_reseau: bool = True  # décocher pour un disque local

    @classmethod
    def depuis(cls, d: Mapping[str, Any] | None) -> ConfigDossier:
        d = dict(d or {})
        c = cls(actif=bool(d.get("actif", False)), chemin=str(d.get("chemin") or "").strip(),
                exiger_reseau=bool(d.get("exiger_reseau", True)))
        for k, mini, maxi in (("frequence_h", 1, 24 * 30), ("garder", 1, 365)):
            try:
                setattr(c, k, max(mini, min(maxi, int(d.get(k) or getattr(c, k)))))
            except (TypeError, ValueError):
                pass
        return c

    def public(self) -> dict[str, Any]:
        return asdict(self)


def valider_chemin(chemin: str, racines: tuple[str, ...]) -> str:
    """Chemin absolu placé sous un des dossiers autorisés (jamais dans la base ni dans le système), sinon ValueError."""
    p = PurePosixPath(chemin)
    if not p.is_absolute() or ".." in p.parts or not any(PurePosixPath(r) in p.parents for r in racines):
        raise ValueError(f"Dossier attendu sous {' ou '.join(r + '/' for r in racines)}, par exemple {racines[0]}/NAS/linky_tic")
    return str(p)


def montages() -> list[tuple[str, str]]:
    """Points de montage du système et leur type (cifs, nfs4, ext4…), dans l'ordre du noyau."""
    try:
        lignes = Path("/proc/self/mountinfo").read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []
    trouves = []
    for l in lignes:
        avant, _, apres = l.partition(" - ")
        champs = avant.split()
        if len(champs) > 4 and apres:
            point = champs[4]
            for code, car in (("\\040", " "), ("\\011", "\t"), ("\\012", "\n"), ("\\134", "\\")):
                point = point.replace(code, car)
            trouves.append((point, apres.split()[0]))
    return trouves


def est_reseau(type_: str | None) -> bool:
    return bool(type_) and (type_ in _RESEAU or type_.startswith("fuse."))


def montage_de(chemin: str) -> tuple[str, str] | None:
    """Montage qui porte ce chemin : le point de montage le plus proche, le dernier monté."""
    p, choix, longueur = PurePosixPath(chemin), None, -1
    for point, type_ in montages():
        m = PurePosixPath(point)
        if (m == p or m in p.parents) and len(m.parts) >= longueur:
            choix, longueur = (point, type_), len(m.parts)
    return choix


def type_montage(chemin: str) -> str | None:
    m = montage_de(chemin)
    return m[1] if m else None


def support(chemin: str, racines: tuple[str, ...]) -> str:
    """« reseau » (partage), « disque » (autre disque monté, USB par exemple) ou « local » : le disque de l'installation
    elle-même, où la copie serait perdue en même temps que la base."""
    m = montage_de(chemin)
    if m and est_reseau(m[1]):
        return "reseau"
    return "disque" if m and any(PurePosixPath(r) in PurePosixPath(m[0]).parents for r in racines) else "local"


def partages(racines: tuple[str, ...]) -> list[dict[str, str]]:
    """Partages réseau déjà montés sous les dossiers autorisés, proposés dans l'interface."""
    return [{"chemin": p, "type": t} for p, t in dict(montages()).items()
            if est_reseau(t) and any(PurePosixPath(r) in PurePosixPath(p).parents for r in racines)]


def _preparer_dossier(cfg: ConfigDossier, racines: tuple[str, ...]) -> Path:
    if not cfg.chemin:
        raise RuntimeError("Dossier de sauvegarde manquant")
    dossier = Path(valider_chemin(cfg.chemin, racines))
    if cfg.exiger_reseau and not est_reseau(type_montage(str(dossier))):
        # Sans ce contrôle, la copie irait sans prévenir sur le disque de Home Assistant quand le NAS est débranché
        raise RuntimeError(f"Aucun partage réseau monté sur {cfg.chemin} : vérifiez le montage CIFS ou NFS, "
                           "ou décochez « Exiger un partage réseau » pour un disque local")
    reel = dossier.resolve()
    if os.name != "nt":
        valider_chemin(str(reel), racines)  # un lien symbolique ne doit pas faire sortir des dossiers autorisés
    reel.mkdir(parents=True, exist_ok=True)
    return reel


def _exports(dossier: Path) -> list[Path]:
    return sorted((f for f in dossier.iterdir() if est_export(f.name)), key=lambda f: f.name)


def _ecrire(dossier: Path, nom: str, contenu: bytes) -> None:
    """Écrit sous un nom provisoire puis renomme : une copie interrompue ne passe jamais pour une sauvegarde valable."""
    provisoire = dossier / f"{nom}.partiel"
    try:
        with provisoire.open("wb") as f:
            f.write(contenu)
            f.flush()
            os.fsync(f.fileno())
        if provisoire.stat().st_size != len(contenu):
            raise RuntimeError("Copie incomplète")
        provisoire.replace(dossier / nom)
    except BaseException:
        provisoire.unlink(missing_ok=True)
        raise


def _copier(cfg: ConfigDossier, racines: tuple[str, ...], nom: str, contenu: bytes) -> list[str]:
    dossier = _preparer_dossier(cfg, racines)
    _ecrire(dossier, nom, contenu)
    supprimes = []
    serie = meme_serie(nom)
    for ancien in [f for f in _exports(dossier) if serie(f.name)][: -cfg.garder]:
        ancien.unlink()
        supprimes.append(ancien.name)
    return supprimes


def _tester_dossier(cfg: ConfigDossier, racines: tuple[str, ...]) -> str:
    dossier = _preparer_dossier(cfg, racines)
    _ecrire(dossier, f"{PREFIXE}test.txt", b"Linky TIC : test d'ecriture\n")
    (dossier / f"{PREFIXE}test.txt").unlink()
    ou = {"reseau": f"partage réseau {type_montage(str(dossier))}", "disque": "autre disque monté"}.get(
        support(str(dossier), racines), "⚠️ DISQUE LOCAL de cette installation, pas un NAS")
    return f"Dossier accessible ({ou}) : écriture et suppression autorisées ({len(_exports(dossier))} sauvegarde(s) déjà présente(s))"


async def _dans_un_fil(fonction, *args):
    """Comme asyncio.to_thread, dans un fil à part : un serveur qui ne répond plus bloque son fil pour longtemps, et
    quelques essais suffiraient à épuiser ceux que partage tout l'add-on."""
    boucle = asyncio.get_running_loop()
    f = boucle.create_future()

    def rendre(resultat, erreur):
        if not f.done():
            f.set_exception(erreur) if erreur else f.set_result(resultat)

    def travail():
        resultat = erreur = None
        try:
            resultat = fonction(*args)
        except Exception as e:  # noqa: BLE001 : rendue à l'appelant
            erreur = e
        try:
            boucle.call_soon_threadsafe(rendre, resultat, erreur)
        except RuntimeError:  # add-on arrêté entre-temps
            pass

    threading.Thread(target=travail, name="sauvegarde", daemon=True).start()
    return await asyncio.wait_for(f, DELAI_DOSSIER)


async def _dans_dossier(fonction, *args):
    try:
        return await _dans_un_fil(fonction, *args)
    except TimeoutError:
        raise RuntimeError("Le dossier ne répond pas : partage réseau injoignable ?") from None
    except PermissionError as e:
        raise RuntimeError(f"Écriture refusée dans ce dossier ({e.strerror}) : vérifiez les droits du partage") from None
    except OSError as e:
        raise RuntimeError(f"Dossier inaccessible : {e.strerror or e}") from None


async def copier_dossier(cfg: ConfigDossier, racines: tuple[str, ...], nom: str, contenu: bytes) -> list[str]:
    """Copie le fichier, puis ne garde que les `garder` exports les plus récents. Retour : fichiers supprimés."""
    return await _dans_dossier(_copier, cfg, racines, nom, contenu)


async def tester_dossier(cfg: ConfigDossier, racines: tuple[str, ...]) -> str:
    return await _dans_dossier(_tester_dossier, cfg, racines)


# ---------------------------------------------------------------------- destinations (plusieurs, servies en même temps)

TYPES_DESTINATION = {"cifs": pt.ConfigPartage, "nfs": pt.ConfigPartage, "webdav": ConfigWebdav, "dossier": ConfigDossier}
ConfigDestination = ConfigDossier | ConfigWebdav | pt.ConfigPartage
MAX_DESTINATIONS = 20


def config_destination(d: Mapping[str, Any]) -> ConfigDestination:
    try:
        return TYPES_DESTINATION[str(d.get("type"))].depuis(d)
    except KeyError:
        raise ValueError("Type de destination inconnu") from None


def adresse(cfg: ConfigDestination) -> str:
    if isinstance(cfg, pt.ConfigPartage):
        return cfg.adresse
    return cfg.chemin if isinstance(cfg, ConfigDossier) else cfg.url


def valider_destination(cfg: ConfigDestination, racines: tuple[str, ...]) -> None:
    """Adresse complète et normalisée, sinon ValueError."""
    if isinstance(cfg, pt.ConfigPartage):
        cfg.adresse = pt.normaliser(cfg.type, cfg.adresse)
    elif isinstance(cfg, ConfigDossier):
        cfg.chemin = valider_chemin(cfg.chemin, racines)
    elif not cfg.url.startswith(("http://", "https://")):
        raise ValueError("Adresse WebDAV attendue, par exemple https://nas.local:5006/sauvegardes/")


async def _sur_partage(fonction, *args):
    try:
        return await _dans_un_fil(fonction, *args)
    except TimeoutError:
        raise RuntimeError("Le serveur ne répond plus") from None


async def deposer(cfg: ConfigDestination, racines: tuple[str, ...], nom: str, contenu: bytes) -> list[str]:
    if isinstance(cfg, pt.ConfigPartage):
        return await _sur_partage(pt.copier, cfg, nom, contenu, meme_serie(nom))
    if isinstance(cfg, ConfigDossier):
        return await copier_dossier(cfg, racines, nom, contenu)
    return await envoyer(cfg, nom, contenu)


async def essayer(cfg: ConfigDestination, racines: tuple[str, ...]) -> str:
    if isinstance(cfg, pt.ConfigPartage):
        return await _sur_partage(pt.tester, cfg, f"{PREFIXE}test.txt", est_export)
    return await (tester_dossier(cfg, racines) if isinstance(cfg, ConfigDossier) else tester(cfg))
