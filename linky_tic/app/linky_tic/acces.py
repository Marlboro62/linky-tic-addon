"""Mot de passe facultatif de l'interface, pour l'accès sans Home Assistant (Docker, Proxmox, port direct de l'add-on).

- Sans mot de passe enregistré, rien ne change : l'accès reste ouvert.
- L'interface ouverte depuis Home Assistant (ingress) n'est jamais concernée : Home Assistant a déjà identifié l'utilisateur.
- Le mot de passe n'est pas gardé : seule son empreinte (scrypt) l'est, dans acces.json, à côté des options. Hors de la
  base : une base restaurée ne change pas l'accès. Mot de passe oublié : supprimer ce fichier.
- La connexion donne un cookie signé, valable 30 jours ; changer le mot de passe déconnecte tous les navigateurs.
- /api/capteurs/valeurs (mode YAML) est lu par Home Assistant avec une clé à part, qui n'ouvre rien d'autre.
"""

from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import logging
import os
import secrets
import time
from importlib import resources
from pathlib import Path
from typing import Any

from aiohttp import web

from .droits import SUPERVISOR

log = logging.getLogger(__name__)

LONGUEUR_MIN, LONGUEUR_MAX = 8, 200
DUREE_SESSION = 30 * 86400  # secondes
ESSAIS_MAX, ATTENTE = 5, 60  # après 5 erreurs, une minute d'attente (par adresse)
TAILLE_MAX = 4096  # octets acceptés avant connexion
OUVERTES = frozenset({"/api/sante", "/api/connexion"})
VALEURS = "/api/capteurs/valeurs"


def _empreinte(mot_de_passe: str, sel: bytes) -> str:
    return hashlib.scrypt(mot_de_passe.encode(), salt=sel, n=2**14, r=8, p=1, dklen=32).hex()


class Acces:
    def __init__(self, cfg: Any) -> None:
        self.cfg = cfg
        self.fichier = Path(cfg.chemin_options).with_name("acces.json")
        self._verrou = asyncio.Lock()  # une vérification à la fois : scrypt coûte 16 Mo
        self._erreurs: dict[str, tuple[int, float]] = {}
        self._d: dict[str, str] | None = self._lire()

    def _lire(self) -> dict[str, str] | None:
        """None : pas de mot de passe. Fichier illisible : accès fermé plutôt qu'ouvert sans le dire."""
        try:
            d = json.loads(self.fichier.read_text(encoding="utf-8"))
            if all(isinstance(d[k], str) and d[k] for k in ("sel", "empreinte", "cle", "jeton")):
                bytes.fromhex(d["sel"]), bytes.fromhex(d["cle"])
                return d
        except FileNotFoundError:
            return None
        except (OSError, ValueError, KeyError, TypeError):
            pass
        log.error("%s est illisible : accès direct fermé. Supprimez ce fichier pour retirer le mot de passe", self.fichier)
        return {}

    @property
    def actif(self) -> bool:
        return self._d is not None

    @property
    def jeton(self) -> str | None:
        """Clé de lecture des capteurs YAML, si un mot de passe protège l'interface."""
        return (self._d or {}).get("jeton")

    # ------------------------------------------------------------------ mot de passe

    async def verifier(self, mot_de_passe: Any, adresse: str) -> bool:
        """Compare le mot de passe ; HTTPTooManyRequests après trop d'erreurs depuis cette adresse."""
        async with self._verrou:
            maintenant = time.monotonic()
            self._erreurs = {a: (n, t) for a, (n, t) in self._erreurs.items() if maintenant - t < ATTENTE}
            n = self._erreurs.get(adresse, (0, 0.0))[0]
            if n >= ESSAIS_MAX:
                raise web.HTTPTooManyRequests(text="Trop d'essais : attendez une minute", headers={"Retry-After": str(ATTENTE)})
            d = self._d or {}
            ok = False
            if d and isinstance(mot_de_passe, str) and len(mot_de_passe) <= LONGUEUR_MAX:
                ok = hmac.compare_digest(await asyncio.to_thread(_empreinte, mot_de_passe, bytes.fromhex(d["sel"])), d["empreinte"])
            if ok:
                self._erreurs.pop(adresse, None)
            else:
                self._erreurs[adresse] = (n + 1, maintenant)
                log.warning("Connexion refusée depuis %s (mot de passe incorrect)", adresse)
            return ok

    async def changer(self, nouveau: Any) -> None:
        """Enregistre un nouveau mot de passe, ou le retire s'il est vide. ValueError s'il ne convient pas."""
        if not isinstance(nouveau, str):
            raise ValueError("Mot de passe attendu")
        if not nouveau:
            self.fichier.unlink(missing_ok=True)
            self._d = None
            return
        if not LONGUEUR_MIN <= len(nouveau) <= LONGUEUR_MAX:
            raise ValueError(f"Mot de passe : {LONGUEUR_MIN} caractères au moins")
        sel = secrets.token_bytes(16)
        d = {"sel": sel.hex(), "empreinte": await asyncio.to_thread(_empreinte, nouveau, sel), "cle": secrets.token_hex(32),
             "jeton": self.jeton or secrets.token_urlsafe(32)}  # gardé : la configuration YAML reste valable
        tmp = self.fichier.with_suffix(".json.tmp")
        tmp.unlink(missing_ok=True)
        with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf-8") as f:
            json.dump(d, f)
        os.replace(tmp, self.fichier)
        self._d = d

    # ------------------------------------------------------------------ session

    def _cookie(self) -> str:
        """Nom propre à l'installation : deux Linky TIC à la même adresse (deux ports) partagent leurs cookies."""
        return f"linky_tic_{(self._d or {}).get('sel', '')[:8]}"

    def _signature(self, expire: str) -> str:
        return hmac.new(bytes.fromhex((self._d or {})["cle"]), expire.encode(), hashlib.sha256).hexdigest()

    def ouvrir(self, req: web.Request, reponse: web.Response) -> None:
        expire = str(int(time.time()) + DUREE_SESSION)
        https = req.secure or req.headers.get("X-Forwarded-Proto", "").lower() == "https"
        reponse.set_cookie(self._cookie(), f"{expire}.{self._signature(expire)}", max_age=DUREE_SESSION, httponly=True,
                           samesite="Lax", secure=https, path="/")

    def fermer(self, reponse: web.Response) -> None:
        reponse.del_cookie(self._cookie(), path="/")

    def session(self, req: web.Request) -> bool:
        if not self._d:
            return False
        expire, _, signature = req.cookies.get(self._cookie(), "").partition(".")
        return (expire.isascii() and expire.isdigit() and signature.isascii()
                and hmac.compare_digest(signature, self._signature(expire)) and int(expire) > time.time())

    def par_home_assistant(self, req: web.Request) -> bool:
        """Requête de l'ingress, reconnue à l'adresse du Supervisor : un en-tête, lui, peut être ajouté par n'importe qui."""
        return not self.cfg.autonome and req.remote == SUPERVISOR

    def _cle_capteurs(self, req: web.Request) -> bool:
        recu = req.headers.get("Authorization", "").removeprefix("Bearer ").strip()
        return bool(self.jeton) and hmac.compare_digest(recu.encode(), self.jeton.encode())

    def middleware(self):
        page = (resources.files("linky_tic") / "web" / "connexion.html").read_bytes()

        @web.middleware
        async def controle(req: web.Request, handler):
            if not self.actif or self.par_home_assistant(req) or self.session(req):
                return await handler(req)
            ressource = req.match_info.route.resource
            chemin = ressource.canonical if ressource is not None else ""
            if chemin in OUVERTES or (chemin == VALEURS and req.method in ("GET", "HEAD") and self._cle_capteurs(req)):
                return await handler(req)
            if chemin == "/" and req.method == "GET":
                return web.Response(body=page, status=401, content_type="text/html", charset="utf-8", headers={"Cache-Control": "no-store"})
            raise web.HTTPUnauthorized(text="Connexion requise")

        return controle

    # ------------------------------------------------------------------ routes

    async def _corps(self, req: web.Request) -> dict[str, Any]:
        if req.content_length is None or req.content_length > TAILLE_MAX:
            raise web.HTTPBadRequest(text="Requête invalide")
        try:
            d = await req.json()
        except ValueError:
            d = None
        if not isinstance(d, dict):
            raise web.HTTPBadRequest(text="Requête invalide")
        return d

    async def connexion(self, req: web.Request) -> web.Response:
        d = await self._corps(req)
        if self.actif and not await self.verifier(d.get("mot_de_passe"), req.remote or "?"):
            raise web.HTTPForbidden(text="Mot de passe incorrect")
        r = web.json_response({"ok": True})
        if self.actif:
            self.ouvrir(req, r)
        return r

    async def deconnexion(self, req: web.Request) -> web.Response:
        r = web.json_response({"ok": True})
        self.fermer(r)
        return r

    async def lire(self, req: web.Request) -> web.Response:
        return web.json_response({"actif": self.actif, "home_assistant": self.par_home_assistant(req), "minimum": LONGUEUR_MIN,
                                  "fichier": str(self.fichier)})

    async def enregistrer(self, req: web.Request) -> web.Response:
        """Définit, change ou retire le mot de passe. L'actuel est demandé, sauf depuis Home Assistant (mot de passe oublié)."""
        d = await self._corps(req)
        if self.actif and not self.par_home_assistant(req) and not await self.verifier(d.get("actuel"), req.remote or "?"):
            raise web.HTTPForbidden(text="Mot de passe actuel incorrect")
        try:
            await self.changer(d.get("nouveau"))
        except ValueError as e:
            raise web.HTTPBadRequest(text=str(e)) from None
        except OSError as e:
            raise web.HTTPInternalServerError(text=f"Enregistrement impossible : {e}") from None
        log.info("Mot de passe de l'interface %s", "enregistré" if self.actif else "retiré")
        r = web.json_response({"ok": True, "actif": self.actif})
        if self.actif and not self.par_home_assistant(req):
            self.ouvrir(req, r)
        return r
