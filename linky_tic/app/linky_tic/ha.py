"""Client de l'API WebSocket et REST de Home Assistant (jeton du Supervisor)."""

from __future__ import annotations

import asyncio
import itertools
import logging
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime, timedelta
from typing import Any

import aiohttp

log = logging.getLogger(__name__)


class ErreurHA(Exception):
    pass


MUET = ("unavailable", "unknown", None)


def situation(id_: str, contenu: list[str], etats: dict[str, dict], puissance: str | None = None) -> dict[str, Any]:
    """État actuel d'un appareil suivi : capteur de puissance, watts, allumé ou éteint, joignable.

    Le capteur de puissance est celui du tableau Énergie, sinon celui du même appareil. S'il y en a plusieurs (multiprise),
    rien ne dit lequel correspond au compteur : aucun n'est retenu.
    """
    valeur = lambda i: (etats.get(i) or {}).get("state")  # noqa: E731
    if not puissance:
        p = [i for i in contenu if i.startswith("sensor.") and ((etats.get(i) or {}).get("attributes") or {}).get("device_class") == "power"]
        puissance = p[0] if len(p) == 1 else None
    commandes = [i for i in contenu if i.startswith(("switch.", "light.")) and valeur(i) in ("on", "off")]
    watts = None
    if puissance and valeur(puissance) not in MUET:
        try:
            watts = float(valeur(puissance)) * {"kW": 1000, "MW": 1e6}.get(etats[puissance]["attributes"].get("unit_of_measurement"), 1)
        except (KeyError, ValueError):
            pass
    return {"puissance": puissance, "watts": watts, "allume": valeur(commandes[0]) == "on" if len(commandes) == 1 else None,
            "joignable": valeur(id_) not in MUET if id_ in etats else None}


class ClientHA:
    def __init__(self, url_ws: str, url_rest: str, jeton: str):
        self.url_ws = url_ws
        self.url_rest = url_rest.rstrip("/")
        self.jeton = jeton
        self._session: aiohttp.ClientSession | None = None
        self._ws: aiohttp.ClientWebSocketResponse | None = None
        self._ids = itertools.count(1)
        self._attentes: dict[int, asyncio.Future] = {}
        self._abonnements: dict[int, Callable[[dict], Awaitable[None] | None]] = {}
        self._lecteur: asyncio.Task | None = None
        self.version: str | None = None
        self.connecte = asyncio.Event()

    async def connecter(self) -> None:
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession()
        self._ws = await self._session.ws_connect(self.url_ws, heartbeat=30, max_msg_size=0)
        msg = await self._ws.receive_json()
        if msg.get("type") != "auth_required":
            raise ErreurHA(f"Réponse inattendue : {msg}")
        await self._ws.send_json({"type": "auth", "access_token": self.jeton})
        msg = await self._ws.receive_json()
        if msg.get("type") != "auth_ok":
            raise ErreurHA("Authentification refusée par Home Assistant")
        self.version = msg.get("ha_version")
        self._lecteur = asyncio.create_task(self._lire())
        self.connecte.set()
        log.info("Connecté à Home Assistant %s", self.version)

    async def fermer(self) -> None:
        self.connecte.clear()
        if self._lecteur:
            self._lecteur.cancel()
        if self._ws and not self._ws.closed:
            await self._ws.close()
        if self._session and not self._session.closed:
            await self._session.close()

    async def _lire(self) -> None:
        assert self._ws is not None
        try:
            async for m in self._ws:
                if m.type != aiohttp.WSMsgType.TEXT:
                    continue
                msg = m.json()
                for item in msg if isinstance(msg, list) else [msg]:
                    await self._traiter(item)
        finally:
            self.connecte.clear()
            for f in self._attentes.values():
                if not f.done():
                    f.set_exception(ErreurHA("Connexion à Home Assistant perdue"))
            self._attentes.clear()

    async def _traiter(self, msg: dict) -> None:
        i = msg.get("id")
        if msg.get("type") == "event" and i in self._abonnements:
            try:
                r = self._abonnements[i](msg["event"])
                if asyncio.iscoroutine(r):
                    await r
            except Exception:
                log.exception("Erreur dans le traitement d'un événement")
            return
        f = self._attentes.pop(i, None)
        if f and not f.done():
            if msg.get("success", True):
                f.set_result(msg.get("result"))
            else:
                f.set_exception(ErreurHA(str(msg.get("error"))))

    async def commande(self, type_: str, delai: float = 300, **donnees: Any) -> Any:
        if self._ws is None or self._ws.closed:
            raise ErreurHA("Non connecté à Home Assistant")
        i = next(self._ids)
        f = asyncio.get_running_loop().create_future()
        self._attentes[i] = f
        await self._ws.send_json({"id": i, "type": type_, **donnees})
        return await asyncio.wait_for(f, delai)

    async def abonner_etats(self, rappel: Callable[[dict], Awaitable[None] | None]) -> None:
        if self._ws is None:
            raise ErreurHA("Non connecté à Home Assistant")
        i = next(self._ids)
        f = asyncio.get_running_loop().create_future()
        self._attentes[i] = f
        self._abonnements[i] = rappel
        await self._ws.send_json({"id": i, "type": "subscribe_events", "event_type": "state_changed"})
        await asyncio.wait_for(f, 30)

    async def etats(self) -> list[dict]:
        return await self.commande("get_states")

    async def historique(self, entites: list[str], debut: datetime, fin: datetime) -> dict[str, list[dict]]:
        return await self.commande(
            "history/history_during_period",
            start_time=debut.isoformat(),
            end_time=fin.isoformat(),
            entity_ids=entites,
            minimal_response=True,
            no_attributes=True,
            significant_changes_only=False,
        ) or {}

    async def statistiques(self, ids: list[str], debut: datetime, fin: datetime, periode: str = "hour") -> dict[str, list[dict]]:
        return await self.commande(
            "recorder/statistics_during_period",
            start_time=debut.isoformat(),
            end_time=fin.isoformat(),
            statistic_ids=ids,
            period=periode,
            types=["state", "sum"],
            units={"energy": "kWh"},  # index publiés en Wh ou MWh : convertis par Home Assistant
        ) or {}

    async def _energie(self) -> dict[str, Any]:
        """Préférences du tableau de bord Énergie ; vide s'il n'a jamais été configuré."""
        try:
            return await self.commande("energy/get_prefs", delai=20) or {}
        except ErreurHA as e:
            if "No prefs" in str(e) or "not_found" in str(e):  # tableau Énergie jamais configuré
                return {}
            raise

    async def appareils(self) -> list[dict[str, Any]]:
        """Appareils individuels du tableau de bord Énergie : statistique, nom affiché, appareil qui le contient."""
        suivis = [d for d in (await self._energie()).get("device_consumption") or [] if d.get("stat_consumption")]
        if not suivis:
            return []
        etats = {e["entity_id"]: e for e in await self.etats()}
        try:
            registre = (await self.commande("config/entity_registry/list_for_display", delai=20) or {}).get("entities") or []
        except (ErreurHA, TimeoutError) as e:  # la page reste utile sans : seuls l'état et l'estimation manquent
            log.debug("Registre des entités illisible : %s", e)
            registre = []
        contenu: dict[str, list[str]] = {}
        for e in registre:
            if e.get("di"):
                contenu.setdefault(e["di"], []).append(e["ei"])
        appareil_de = {i: ids for ids in contenu.values() for i in ids}
        out = []
        for d in suivis:
            id_ = d["stat_consumption"]
            nom = d.get("name") or ((etats.get(id_) or {}).get("attributes") or {}).get("friendly_name") or id_
            out.append({"id": id_, "nom": nom, "compris_dans": d.get("included_in_stat"),
                        **situation(id_, appareil_de.get(id_, []), etats, d.get("stat_rate"))})
        return out

    async def panneaux(self) -> list[str]:
        """Statistiques des panneaux solaires du tableau de bord Énergie."""
        return [s["stat_energy_from"] for s in (await self._energie()).get("energy_sources") or [] if s.get("type") == "solar" and s.get("stat_energy_from")]

    async def consommations(self, ids: list[str], debut: datetime, fin: datetime) -> dict[str, list[tuple[datetime, float]]]:
        """kWh de chaque heure (début de l'heure, UTC), par statistique."""
        return await self._par_heure(ids, debut, fin, "change", {"energy": "kWh"})

    async def puissances(self, ids: list[str], debut: datetime, fin: datetime) -> dict[str, list[tuple[datetime, float]]]:
        """Puissance moyenne de chaque heure, en watts."""
        return await self._par_heure(ids, debut, fin, "mean", {"power": "W"})

    async def heure_entamee(self, ids: list[str], maintenant: datetime) -> dict[str, list[tuple[datetime, float]]]:
        """kWh de l'heure en cours et de la précédente (pas encore dans les statistiques horaires), par pas de 5 minutes."""
        debut = maintenant.replace(minute=0, second=0, microsecond=0) - timedelta(hours=1)
        out: dict[str, dict[datetime, float]] = {i: {} for i in ids}
        r = await self._statistiques(ids, debut, maintenant, "5minute", "change", {"energy": "kWh"})
        for i, lignes in r.items():
            for t, v in lignes:
                h = t.replace(minute=0)
                out[i][h] = out[i].get(h, 0.0) + v
        return {i: sorted(v.items()) for i, v in out.items()}

    async def _par_heure(self, ids: list[str], debut: datetime, fin: datetime, valeur: str, unites: dict[str, str]) -> dict[str, list[tuple[datetime, float]]]:
        """Statistiques horaires lues mois par mois."""
        out: dict[str, list[tuple[datetime, float]]] = {i: [] for i in ids}
        while debut < fin:
            suite = min(fin, debut + timedelta(days=31))
            for i, lignes in (await self._statistiques(ids, debut, suite, "hour", valeur, unites)).items():
                out[i] += lignes
            debut = suite
        return out

    async def _statistiques(self, ids: list[str], debut: datetime, fin: datetime, pas: str, valeur: str, unites: dict[str, str]) -> dict[str, list[tuple[datetime, float]]]:
        r = await self.commande("recorder/statistics_during_period", start_time=debut.isoformat(), end_time=fin.isoformat(),
                                statistic_ids=ids, period=pas, types=[valeur], units=unites, delai=60) or {}
        return {i: [(datetime.fromtimestamp(l["start"] / 1000, UTC), float(l[valeur])) for l in lignes if l.get(valeur) is not None]
                for i, lignes in r.items() if i in ids}

    async def importer_statistiques(self, metadonnees: dict, lignes: list[dict]) -> None:
        try:
            await self.commande("recorder/import_statistics", metadata=metadonnees, stats=lignes)
        except ErreurHA as e:
            # Versions de HA qui ne connaissent pas mean_type / unit_class
            if "extra keys" not in str(e) and "mean_type" not in str(e) and "unit_class" not in str(e):
                raise
            meta = {k: v for k, v in metadonnees.items() if k not in ("mean_type", "unit_class")}
            await self.commande("recorder/import_statistics", metadata=meta, stats=lignes)

    async def supprimer_etat(self, entite: str) -> None:
        assert self._session is not None
        async with self._session.delete(f"{self.url_rest}/states/{entite}", headers={"Authorization": f"Bearer {self.jeton}"},
                                        timeout=aiohttp.ClientTimeout(total=30)) as r:
            if r.status >= 300 and r.status != 404:  # 404 : déjà absente (redémarrage de Home Assistant)
                raise ErreurHA(f"Suppression de {entite} refusée : HTTP {r.status} {await r.text()}")

    async def ecrire_etat(self, entite: str, etat: Any, attributs: dict) -> None:
        assert self._session is not None
        async with self._session.post(
            f"{self.url_rest}/states/{entite}",
            json={"state": etat, "attributes": attributs},
            headers={"Authorization": f"Bearer {self.jeton}"},
            timeout=aiohttp.ClientTimeout(total=30),
        ) as r:
            if r.status >= 300:
                raise ErreurHA(f"Écriture de {entite} refusée : HTTP {r.status} {await r.text()}")
