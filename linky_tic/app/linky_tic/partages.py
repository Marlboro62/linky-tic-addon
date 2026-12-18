"""Copie directe sur un partage CIFS/SMB ou NFS, sans montage : ni droits système, ni réglage dans Home Assistant.

- CIFS : smbprotocol (SMB 2 et 3, Python pur). Adresse copiée de l'Explorateur Windows : \\\\192.168.1.22\\Partage\\dossier
- NFS : libnfs (versions 3 et 4), bibliothèque du système appelée par ctypes. Adresse : 192.168.1.22:/volume1/Partage/dossier

Tout est bloquant ici : sauvegarde.py appelle ces fonctions dans un fil d'exécution, avec un délai.
"""

from __future__ import annotations

import ctypes
import os
import re
import socket
from collections.abc import Mapping
from dataclasses import asdict, dataclass
from typing import Any

PORTS = {"cifs": 445, "nfs": 2049}
EXEMPLES = {"cifs": r"\\192.168.1.22\Partage\linky_tic", "nfs": "192.168.1.22:/volume1/Partage/linky_tic"}
DELAI_CONNEXION = 15  # secondes


@dataclass
class ConfigPartage:
    type: str = "cifs"
    actif: bool = False
    adresse: str = ""
    utilisateur: str = ""  # CIFS
    mot_de_passe: str = ""  # CIFS
    uid: int = 0  # NFS : identité numérique présentée au serveur
    gid: int = 0
    frequence_h: int = 24
    garder: int = 7

    @classmethod
    def depuis(cls, d: Mapping[str, Any]) -> ConfigPartage:
        c = cls(type=str(d.get("type")), actif=bool(d.get("actif", False)), adresse=str(d.get("adresse") or "").strip(),
                utilisateur=str(d.get("utilisateur") or "").strip(), mot_de_passe=str(d.get("mot_de_passe") or ""))
        for k, mini, maxi in (("frequence_h", 1, 24 * 30), ("garder", 1, 365), ("uid", 0, 2**31 - 1), ("gid", 0, 2**31 - 1)):
            try:
                setattr(c, k, max(mini, min(maxi, int(d.get(k) or getattr(c, k)))))
            except (TypeError, ValueError):
                pass
        return c

    def public(self) -> dict[str, Any]:
        return {**asdict(self), "mot_de_passe": bool(self.mot_de_passe)}


def decouper(type_: str, adresse: str) -> tuple[str, list[str]]:
    """Serveur et dossiers d'une adresse CIFS (\\\\serveur\\partage\\…, smb://…) ou NFS (serveur:/export/…, nfs://…)."""
    a = adresse.strip().strip('"')
    if re.match(r"https?://", a, re.I):
        raise ValueError("Adresse http(s) : ajoutez plutôt une destination « HTTP / HTTPS (WebDAV) »")
    a = re.sub(r"^(smb|cifs|nfs):(?=//)", "", a.replace("\\", "/"), flags=re.I)
    if type_ == "nfs" and not a.startswith("//"):
        serveur, deux_points, chemin = a.partition(":")
        chemin = chemin if deux_points and chemin.startswith("/") else ""
    else:
        serveur, _, chemin = a.lstrip("/").partition("/") if a.startswith("//") else ("", "", "")
    parties = [p for p in chemin.split("/") if p]
    if not re.fullmatch(r"[A-Za-z0-9._-]+", serveur) or not parties or any(
            p in (".", "..") or re.search(r'[\x00-\x1f:*?"<>|]', p) for p in parties):
        raise ValueError(f"Adresse attendue sous la forme {EXEMPLES[type_]}")
    return serveur.lower(), parties


def normaliser(type_: str, adresse: str) -> str:
    serveur, parties = decouper(type_, adresse)
    return f"{serveur}:/" + "/".join(parties) if type_ == "nfs" else "\\\\" + "\\".join([serveur, *parties])


def _joindre(serveur: str, type_: str) -> None:
    """Le port répond-il ? Message clair avant de lancer le protocole."""
    try:
        socket.create_connection((serveur, PORTS[type_]), DELAI_CONNEXION).close()
    except socket.gaierror:
        raise RuntimeError(f"Serveur {serveur} introuvable : utilisez plutôt son adresse IP") from None
    except OSError:
        raise RuntimeError(f"{serveur} ne répond pas en {type_.upper()} (port {PORTS[type_]}) : "
                           "appareil éteint, service désactivé ou pare-feu") from None


class PartageCifs:
    def __init__(self, cfg: ConfigPartage) -> None:
        self.cfg = cfg
        self.serveur, self.parties = decouper("cifs", cfg.adresse)
        self.racine = normaliser("cifs", cfg.adresse)
        self._cache: dict = {}
        self._args: dict[str, Any] = {"username": cfg.utilisateur, "password": cfg.mot_de_passe, "port": PORTS["cifs"],
                                      "connection_cache": self._cache, "connection_timeout": DELAI_CONNEXION}

    def __enter__(self) -> PartageCifs:
        try:
            import smbclient
        except ImportError:
            raise RuntimeError("Client CIFS absent (module smbprotocol)") from None
        self._smb = smbclient
        if not self.cfg.utilisateur:
            raise RuntimeError("Utilisateur et mot de passe du partage attendus")
        _joindre(self.serveur, "cifs")
        try:
            self._appel(lambda: smbclient.register_session(self.serveur, **self._args))
            self._creer_dossiers()
        except BaseException:
            self.__exit__()
            raise
        return self

    def __exit__(self, *_: Any) -> None:
        try:
            self._smb.reset_connection_cache(fail_on_error=False, connection_cache=self._cache)
        except Exception:  # noqa: BLE001 : connexion déjà coupée
            pass

    def _creer_dossiers(self) -> None:
        """Pas smbclient.makedirs, qui boucle sans fin si le partage n'existe pas."""
        from smbprotocol import exceptions as ex

        chemin = f"\\\\{self.serveur}\\{self.parties[0]}"
        try:
            self._smb.stat(chemin, **self._args)
        except (ex.SMBException, OSError) as e:
            # Racine illisible pour cet utilisateur : un sous-dossier peut quand même lui être ouvert
            if (getattr(e, "ntstatus", None) or getattr(e, "status", None)) in (0xC00000CC, 0xC000003A, 0xC0000034, 0xC0000225):
                self._traduire(0xC00000CC, "")
        for partie in self.parties[1:]:
            chemin += f"\\{partie}"
            if not self._appel(lambda c=chemin: self._smb.path.isdir(c, **self._args)):
                self._appel(lambda c=chemin: self._smb.mkdir(c, **self._args))

    def _appel(self, f):
        from smbprotocol import exceptions as ex

        try:
            return f()
        except (ex.LogonFailure, ex.SMBAuthenticationError):
            raise RuntimeError("Utilisateur ou mot de passe refusé par le serveur") from None
        except (ex.SMBException, OSError, ValueError) as e:  # SMBOSError porte « ntstatus », les autres « status »
            self._traduire(getattr(e, "ntstatus", None) or getattr(e, "status", None), str(e))

    def _traduire(self, statut: int | None, texte: str) -> None:
        raise RuntimeError({
            0xC00000CC: f"Partage « {self.parties[0]} » introuvable sur {self.serveur}",
            0xC0000022: "Accès refusé : cet utilisateur n'a pas le droit d'écrire dans ce dossier",
            0xC000006D: "Utilisateur ou mot de passe refusé par le serveur",
            0xC0000072: "Ce compte est désactivé sur le serveur",
            0xC0000234: "Ce compte est verrouillé sur le serveur",
            0xC000007F: "Plus de place sur le serveur",
            0xC0000044: "Quota dépassé sur le serveur",
        }.get(statut, f"Erreur CIFS : {texte}")) from None

    def _chemin(self, nom: str) -> str:
        return f"{self.racine}\\{nom}"

    def ecrire(self, nom: str, contenu: bytes) -> None:
        def f():
            with self._smb.open_file(self._chemin(nom), mode="wb", **self._args) as flux:
                flux.write(contenu)
            return self._smb.stat(self._chemin(nom), **self._args).st_size
        if self._appel(f) != len(contenu):
            raise RuntimeError("Copie incomplète")

    def renommer(self, ancien: str, nouveau: str) -> None:
        self._appel(lambda: self._smb.replace(self._chemin(ancien), self._chemin(nouveau), **self._args))

    def supprimer(self, nom: str) -> None:
        self._appel(lambda: self._smb.remove(self._chemin(nom), **self._args))

    def lister(self) -> list[str]:
        return self._appel(lambda: self._smb.listdir(self.racine, **self._args))


class _Entree(ctypes.Structure):
    """Début de struct nfsdirent (libnfs) : seuls ces deux champs sont lus."""


_Entree._fields_ = [("suivante", ctypes.POINTER(_Entree)), ("nom", ctypes.c_char_p)]


def _libnfs() -> ctypes.CDLL:
    for nom in ("libnfs.so.14", "libnfs.so.13"):  # libnfs 4 et 5 ; la 6 a changé l'ordre des arguments de nfs_write
        try:
            lib = ctypes.CDLL(nom)
            break
        except OSError:
            continue
    else:
        raise RuntimeError("Client NFS absent : installez le paquet libnfs14 (conteneur Proxmox : apt install libnfs14)")
    p, s, i = ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int
    for nom, retour, args in (
        ("nfs_init_context", p, []), ("nfs_destroy_context", None, [p]), ("nfs_get_error", s, [p]),
        ("nfs_set_version", i, [p, i]), ("nfs_set_uid", None, [p, i]), ("nfs_set_gid", None, [p, i]),
        ("nfs_set_timeout", None, [p, i]), ("nfs_mount", i, [p, s, s]), ("nfs_mkdir", i, [p, s]),
        ("nfs_open2", i, [p, s, i, i, ctypes.POINTER(p)]), ("nfs_write", i, [p, p, ctypes.c_uint64, p]),
        ("nfs_fsync", i, [p, p]), ("nfs_close", i, [p, p]), ("nfs_rename", i, [p, s, s]), ("nfs_unlink", i, [p, s]),
        ("nfs_opendir", i, [p, s, ctypes.POINTER(p)]), ("nfs_readdir", ctypes.POINTER(_Entree), [p, p]),
        ("nfs_closedir", None, [p, p]),
    ):
        f = getattr(lib, nom)
        f.restype, f.argtypes = retour, args
    return lib


class PartageNfs:
    BLOC = 64 * 1024
    O_ECRITURE = 0o1 | 0o100  # O_WRONLY | O_CREAT, valeurs de Linux

    def __init__(self, cfg: ConfigPartage) -> None:
        self.cfg = cfg
        self.serveur, self.parties = decouper("nfs", cfg.adresse)
        self._ctx: int | None = None
        self._sous: list[str] = []  # dossiers sous le point monté

    def __enter__(self) -> PartageNfs:
        self._lib = _libnfs()
        _joindre(self.serveur, "nfs")
        try:
            self._monter()
            for n in range(1, len(self._sous) + 1):
                chemin, rep = ("/" + "/".join(self._sous[:n])).encode(), ctypes.c_void_p()
                if self._lib.nfs_opendir(self._ctx, chemin, ctypes.byref(rep)) == 0:
                    self._lib.nfs_closedir(self._ctx, rep)
                else:
                    self._verifier(self._lib.nfs_mkdir(self._ctx, chemin))
        except BaseException:
            self.__exit__()
            raise
        return self

    def __exit__(self, *_: Any) -> None:
        if self._ctx:
            self._lib.nfs_destroy_context(self._ctx)
            self._ctx = None

    def _monter(self) -> None:
        """L'export n'est pas connu d'avance (/volume1/Partage ou un de ses dossiers) : on essaie l'adresse entière, puis ses
        parents ; les dossiers restants sont créés s'ils manquent. NFS 3 d'abord, puis NFS 4."""
        refus = ""
        for version in (3, 4):
            for n in range(len(self.parties), 0, -1):
                self._ctx = self._lib.nfs_init_context()
                if not self._ctx:
                    raise RuntimeError("Client NFS : mémoire insuffisante")
                self._lib.nfs_set_version(self._ctx, version)
                self._lib.nfs_set_uid(self._ctx, self.cfg.uid)
                self._lib.nfs_set_gid(self._ctx, self.cfg.gid)
                self._lib.nfs_set_timeout(self._ctx, DELAI_CONNEXION * 1000)
                if self._lib.nfs_mount(self._ctx, self.serveur.encode(), ("/" + "/".join(self.parties[:n])).encode()) == 0:
                    self._sous = self.parties[n:]
                    return
                refus = refus or self._erreur()
                self._lib.nfs_destroy_context(self._ctx)
                self._ctx = None
        raise RuntimeError(f"Partage NFS refusé ou introuvable : vérifiez le chemin complet (Synology : /volume1/…) et que l'adresse IP "
                           f"de Linky TIC est autorisée en lecture/écriture sur le serveur ({refus})")

    def _erreur(self) -> str:
        return (self._lib.nfs_get_error(self._ctx) or b"").decode("utf-8", "replace").strip()

    def _verifier(self, r: int) -> int:
        if r >= 0:
            return r
        if r in (-1, -13):  # EPERM, EACCES
            raise RuntimeError(f"Accès refusé : l'utilisateur {self.cfg.uid} (groupe {self.cfg.gid}) n'a pas le droit d'écrire dans ce dossier. "
                               "Changez l'UID et le GID, ou les droits NFS du serveur (Synology : squash « Mapper tous les utilisateurs sur admin »)")
        if r in (-28, -122):
            raise RuntimeError("Plus de place ou quota dépassé sur le serveur")
        raise RuntimeError(f"Erreur NFS : {self._erreur() or os.strerror(-r)}")

    def _chemin(self, nom: str = "") -> bytes:
        return ("/" + "/".join([*self._sous, *([nom] if nom else [])])).encode()

    def ecrire(self, nom: str, contenu: bytes) -> None:
        fh = ctypes.c_void_p()
        self._lib.nfs_unlink(self._ctx, self._chemin(nom))  # reste éventuel d'une copie interrompue
        # Pas nfs_creat : en NFS 4, libnfs y ouvre le fichier sans droit d'écriture (NFS4ERR_OPENMODE)
        self._verifier(self._lib.nfs_open2(self._ctx, self._chemin(nom), self.O_ECRITURE, 0o640, ctypes.byref(fh)))
        try:
            tampon = ctypes.create_string_buffer(contenu, max(1, len(contenu)))
            fait = 0
            while fait < len(contenu):
                n = self._verifier(self._lib.nfs_write(self._ctx, fh, min(self.BLOC, len(contenu) - fait),
                                                       ctypes.addressof(tampon) + fait))
                if n == 0:
                    raise RuntimeError("Copie incomplète")
                fait += n
            self._verifier(self._lib.nfs_fsync(self._ctx, fh))
        finally:
            ferme = self._lib.nfs_close(self._ctx, fh)
        self._verifier(ferme)

    def renommer(self, ancien: str, nouveau: str) -> None:
        self._verifier(self._lib.nfs_rename(self._ctx, self._chemin(ancien), self._chemin(nouveau)))

    def supprimer(self, nom: str) -> None:
        self._verifier(self._lib.nfs_unlink(self._ctx, self._chemin(nom)))

    def lister(self) -> list[str]:
        rep = ctypes.c_void_p()
        self._verifier(self._lib.nfs_opendir(self._ctx, self._chemin(), ctypes.byref(rep)))
        noms = []
        try:
            while e := self._lib.nfs_readdir(self._ctx, rep):
                noms.append((e.contents.nom or b"").decode("utf-8", "replace"))
        finally:
            self._lib.nfs_closedir(self._ctx, rep)
        return [n for n in noms if n not in (".", "..")]


CLIENTS = {"cifs": PartageCifs, "nfs": PartageNfs}


def _ecrire_sur(p: Any, nom: str, contenu: bytes) -> None:
    """Nom provisoire puis renommage : une copie interrompue ne passe jamais pour une sauvegarde valable."""
    provisoire = f"{nom}.partiel"
    try:
        p.ecrire(provisoire, contenu)
        p.renommer(provisoire, nom)
    except BaseException:
        try:
            p.supprimer(provisoire)
        except Exception:  # noqa: BLE001 : rien n'a été créé, ou le serveur ne répond plus
            pass
        raise


def copier(cfg: ConfigPartage, nom: str, contenu: bytes, est_export) -> list[str]:
    """Copie le fichier, puis ne garde que les `garder` exports les plus récents. Retour : fichiers supprimés."""
    with CLIENTS[cfg.type](cfg) as p:
        _ecrire_sur(p, nom, contenu)
        anciens = sorted(n for n in p.lister() if est_export(n))[: -cfg.garder]
        for ancien in anciens:
            p.supprimer(ancien)
        return anciens


def tester(cfg: ConfigPartage, nom: str, est_export) -> str:
    with CLIENTS[cfg.type](cfg) as p:
        _ecrire_sur(p, nom, b"Linky TIC : test d'ecriture\n")
        p.supprimer(nom)
        n = sum(1 for x in p.lister() if est_export(x))
    return f"Connexion {cfg.type.upper()} réussie : écriture et suppression autorisées ({n} sauvegarde(s) déjà présente(s))"
