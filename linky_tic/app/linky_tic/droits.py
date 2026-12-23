"""Droits de l'interface : un utilisateur Home Assistant qui n'est pas administrateur la consulte en lecture seule.

L'ingress transmet l'identifiant de l'utilisateur (X-Remote-User-Id). Son rôle est lu dans la liste des utilisateurs de
Home Assistant ; si elle est indisponible, dans les groupes transmis par le Supervisor (X-Remote-User-Groups, fin 2026).
Rôle inconnu : lecture seule. Sans ingress (port direct, conteneur hors Home Assistant OS), l'accès reste complet.
"""

from __future__ import annotations

import asyncio
import logging
import time
from typing import Any

from aiohttp import web

log = logging.getLogger(__name__)

ADMIN = web.RequestKey("admin", bool) if hasattr(web, "RequestKey") else "admin"
GROUPE_ADMIN = "system-admin"
SUPERVISOR = "172.30.32.2"  # adresse d'où viennent toutes les requêtes de l'ingress
DUREE_ROLES = 60  # secondes

# Seules routes ouvertes en lecture seule : une nouvelle route est donc refusée tant qu'elle n'est pas ajoutée ici
CONSULTATION = frozenset({
    "/", "/{nom}", "/api/etat", "/api/sante", "/api/reglages", "/api/jours", "/api/courbe", "/api/capteur", "/api/prix",
    "/api/mois", "/api/production", "/api/logement", "/api/appareils", "/api/appareils/journee",
    "/api/appareils/compteur", "/api/comparatif", "/api/signaux", "/api/taxes", "/api/mensualites",
    "/api/puissance/analyse", "/api/export/jc144", "/api/offres", "/api/offres/resume", "/api/contrat",
    "/api/contrat/apercu", "/api/capteurs/valeurs",
})


def par_ingress(req: web.Request) -> bool:
    return "X-Ingress-Path" in req.headers or "X-Remote-User-Id" in req.headers or req.remote == SUPERVISOR


def _entete(req: web.Request, nom: str) -> str | None:
    """En-tête présent une seule fois : un doublon (ajouté par le navigateur) n'est pas digne de confiance."""
    valeurs = req.headers.getall(nom, [])
    return valeurs[0] if len(valeurs) == 1 else None


class Droits:
    def __init__(self, service: Any) -> None:
        self.service = service
        self._admins: dict[str, bool] = {}
        self._lu: float | None = None
        self._verrou = asyncio.Lock()

    async def _roles(self) -> dict[str, bool] | None:
        """Utilisateurs de Home Assistant → administrateur ou non ; None si la liste est indisponible."""
        ha = self.service.ha
        commande = getattr(ha, "commande", None)
        async with self._verrou:
            if self._lu is not None and time.monotonic() - self._lu < DUREE_ROLES:
                return self._admins
            if not commande or not ha.connecte.is_set():
                return None
            try:
                utilisateurs = await commande("config/auth/list", delai=5)
                self._admins = {u["id"]: bool(u.get("is_active", True) and (u.get("is_owner") or GROUPE_ADMIN in u.get("group_ids", [])))
                                for u in utilisateurs}
            except Exception:  # noqa: BLE001
                log.debug("config/auth/list", exc_info=True)
                return None
            self._lu = time.monotonic()
            return self._admins

    async def administrateur(self, req: web.Request) -> bool:
        if self.service.cfg.autonome or not par_ingress(req):
            return True
        ident = _entete(req, "X-Remote-User-Id")
        if not ident:
            return False
        roles = await self._roles()
        if roles is not None and ident in roles:
            return roles[ident]
        return GROUPE_ADMIN in (_entete(req, "X-Remote-User-Groups") or "").split(",")

    def middleware(self):
        @web.middleware
        async def controle(req: web.Request, handler):
            req[ADMIN] = await self.administrateur(req)
            ressource = req.match_info.route.resource
            if not req[ADMIN] and ressource is not None and not (
                    req.method in ("GET", "HEAD") and ressource.canonical in CONSULTATION):
                raise web.HTTPForbidden(text="Lecture seule : réservé aux administrateurs de Home Assistant")
            return await handler(req)

        return controle
