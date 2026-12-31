"""Lecture du ZLinky directement dans Zigbee2MQTT (topic zigbee2mqtt/<appareil>), sans passer par Home Assistant.

Le convertisseur LiXee de Zigbee2MQTT publie toute la TIC dans un message JSON ; chaque clé utile est reprise sous
le nom de la grandeur TIC qu'emploie Linky TIC (les mêmes que pour les entités de Home Assistant)."""

from __future__ import annotations

import asyncio
import json
import logging
import secrets
import ssl
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass
from typing import Any

log = logging.getLogger(__name__)


def identifiant(role: str) -> str:
    """Nom de connexion au broker, unique : deux connexions du même nom se coupent l'une l'autre (deux Linky TIC sur le
    même broker, par exemple l'add-on et un NAS). 23 caractères au plus, la limite que tous les brokers acceptent."""
    return f"linky-tic-{role}-{secrets.token_hex(3)}"


# Clé Zigbee2MQTT (convertisseur LiXee ZLinky, mode standard) → grandeur TIC
CLES: dict[str, str] = {
    "current_tier1_summ_delivered": "easf01",
    "current_tier2_summ_delivered": "easf02",
    "current_tier3_summ_delivered": "easf03",
    "current_tier4_summ_delivered": "easf04",
    "current_tier5_summ_delivered": "easf05",
    "current_tier6_summ_delivered": "easf06",
    "current_summ_delivered": "east",
    "current_summ_received": "eait",
    "current_price": "ltarf",
    "current_tarif": "ngtf",
    "status_register": "stge",
    "active_power_max": "smaxsn",
    "drawn_v_a_max_n1": "smaxsn_1",
    "apparent_power": "sinsts",
    "active_power": "ccasn",
    "available_power": "pref",
    "site_id": "prm",
}


# Valeurs de la phase 2, présentes (et non nulles) seulement sur un compteur triphasé
PHASE_2 = ("apparent_power_ph_b", "active_power_max_ph_b", "drawn_v_a_max_n1_p2")
# Mode historique : seules les intensités (A) sont données par phase, et « apparent_power » (PAPP) est déjà le total
INTENSITE_2 = ("rms_current_ph_b", "rms_current_max_ph_b")


def _nombre(v: Any) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0.0


@dataclass
class SourceMqtt:
    hote: str = ""
    port: int = 1883
    utilisateur: str = ""
    mot_de_passe: str = ""
    tls: bool = False
    topic: str = "zigbee2mqtt/Lixee"

    @classmethod
    def depuis_options(cls, o: Mapping[str, Any]) -> SourceMqtt:
        c = cls()
        c.hote = str(o.get("zlinky_mqtt_hote") or "").strip()
        try:
            c.port = int(o.get("zlinky_mqtt_port") or 1883)
        except (TypeError, ValueError):
            c.port = 1883
        c.utilisateur = str(o.get("zlinky_mqtt_utilisateur") or "").strip()
        c.mot_de_passe = str(o.get("zlinky_mqtt_mot_de_passe") or "")
        c.tls = bool(o.get("zlinky_mqtt_tls", False))
        c.topic = str(o.get("zlinky_mqtt_topic") or c.topic).strip().rstrip("/")
        return c


def lire(charge: bytes | str | Mapping[str, Any]) -> dict[str, str]:
    """Valeurs TIC d'un message Zigbee2MQTT, sous forme de texte comme les états de Home Assistant."""
    if isinstance(charge, (bytes, bytearray)):
        charge = charge.decode("utf-8", "replace")
    d = json.loads(charge) if isinstance(charge, str) else dict(charge)
    if not isinstance(d, dict):
        return {}
    out = {}
    for cle, g in CLES.items():
        v = d.get(cle)
        if v is None or isinstance(v, (dict, list)):
            continue
        out[g] = str(v)
    # Zigbee2MQTT joint la version du firmware installé
    maj = d.get("update")
    if isinstance(maj, dict) and maj.get("installed_version"):
        out["firmware"] = str(maj["installed_version"])
    # En triphasé, « apparent_power » est la phase 1 (SINSTS1) ; le total (SINSTS) a sa propre clé
    if any(_nombre(d.get(k)) > 0 for k in PHASE_2):
        out["triphase"] = "1"
        out.pop("sinsts", None)
        if d.get("total_apparent_power") is not None:
            out["sinsts"] = str(d["total_apparent_power"])
    elif any(0 < _nombre(d.get(k)) < 1000 for k in INTENSITE_2):
        out["triphase"] = "1"
    return out


async def ecouter(src: SourceMqtt, rappel: Callable[[dict[str, str]], Awaitable[None]],
                  etat: Callable[[bool, str | None], None] = lambda ok, err: None) -> None:
    """Abonnement au topic du ZLinky, avec reconnexion automatique ; `rappel` reçoit les valeurs de chaque message."""
    import aiomqtt  # importé ici : l'add-on démarre même sans la bibliothèque

    nom = identifiant("zlinky")  # gardé aux reconnexions : le broker remplace alors l'ancienne connexion
    attente = 5
    while True:
        try:
            tls = ssl.create_default_context() if src.tls else None
            async with aiomqtt.Client(hostname=src.hote, port=src.port, username=src.utilisateur or None,
                                      password=src.mot_de_passe or None, tls_context=tls,
                                      identifier=nom, timeout=15) as c:
                await c.subscribe(src.topic)
                etat(True, None)
                attente = 5
                async for m in c.messages:
                    try:
                        valeurs = lire(m.payload)
                    except (ValueError, TypeError):
                        log.debug("message ZLinky illisible sur %s", m.topic)
                        continue
                    if valeurs:
                        await rappel(valeurs)
        except asyncio.CancelledError:
            raise
        except Exception as e:  # noqa: BLE001 (broker injoignable, identifiants refusés…)
            etat(False, str(e) or type(e).__name__)
            log.warning("Broker du ZLinky %s:%s injoignable : %s", src.hote, src.port, e)
        await asyncio.sleep(attente)
        attente = min(attente * 2, 300)
