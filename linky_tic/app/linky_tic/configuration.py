"""Assistant de configuration hors Home Assistant OS (conteneur LXC…) : source du ZLinky et Home Assistant.

Les réglages sont écrits dans le fichier d'options (/data/options.json), puis Linky TIC redémarre (systemd le relance)
pour les appliquer. Dans l'add-on, les options restent celles de Home Assistant : l'assistant n'y est pas proposé."""

from __future__ import annotations

import asyncio
import json
import os
import ssl
from pathlib import Path
from typing import Any

import aiohttp

from . import source_mqtt as smq
from .config import lire_prm

CLES_SOURCE = ("source", "zlinky_mqtt_hote", "zlinky_mqtt_port", "zlinky_mqtt_utilisateur", "zlinky_mqtt_mot_de_passe",
               "zlinky_mqtt_topic", "zlinky_mqtt_tls", "ha_url", "ha_jeton", "option_tarifaire", "prm")


def lire(chemin: str) -> dict[str, Any]:
    p = Path(chemin)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def public(opts: dict[str, Any]) -> dict[str, Any]:
    """Réglages affichés dans l'interface : les secrets ne sont jamais renvoyés, seulement leur présence."""
    out = {k: opts.get(k) for k in CLES_SOURCE if k not in ("zlinky_mqtt_mot_de_passe", "ha_jeton")}
    out["zlinky_mqtt_mot_de_passe"] = bool(opts.get("zlinky_mqtt_mot_de_passe"))
    out["ha_jeton"] = bool(opts.get("ha_jeton"))
    out["source"] = opts.get("source") or None
    out["zlinky_mqtt_port"] = opts.get("zlinky_mqtt_port") or 1883
    out["option_tarifaire"] = opts.get("option_tarifaire") or "auto"
    out["zlinky_mqtt_topic"] = opts.get("zlinky_mqtt_topic") or "zigbee2mqtt/Lixee"
    return out


def valider(d: dict[str, Any], anciens: dict[str, Any]) -> dict[str, Any]:
    """Réglages saisis → valeurs à écrire ; un secret laissé vide garde l'ancien. ValueError si incomplet."""
    source = str(d.get("source") or "").strip().lower()
    if source not in ("mqtt", "ha"):
        raise ValueError("Choisissez où lire le ZLinky : Zigbee2MQTT (MQTT) ou Home Assistant")
    v: dict[str, Any] = {"source": source}
    v["zlinky_mqtt_hote"] = str(d.get("zlinky_mqtt_hote") or "").strip()
    try:
        v["zlinky_mqtt_port"] = int(d.get("zlinky_mqtt_port") or 1883)
    except (TypeError, ValueError):
        raise ValueError("Port du broker invalide") from None
    if not 1 <= v["zlinky_mqtt_port"] <= 65535:
        raise ValueError("Port du broker invalide")
    v["zlinky_mqtt_utilisateur"] = str(d.get("zlinky_mqtt_utilisateur") or "").strip()
    v["zlinky_mqtt_mot_de_passe"] = d.get("zlinky_mqtt_mot_de_passe") or anciens.get("zlinky_mqtt_mot_de_passe") or ""
    v["zlinky_mqtt_topic"] = str(d.get("zlinky_mqtt_topic") or "zigbee2mqtt/Lixee").strip().rstrip("/")
    v["zlinky_mqtt_tls"] = bool(d.get("zlinky_mqtt_tls"))
    o = str(d.get("option_tarifaire") or "auto").strip()
    v["option_tarifaire"] = o.upper() if o.upper() in ("TEMPO", "HC", "BASE") else "auto"
    v["prm"] = lire_prm(d.get("prm"))
    v["ha_url"] = str(d.get("ha_url") or "").strip().rstrip("/")
    if v["ha_url"] and not v["ha_url"].startswith(("http://", "https://")):
        raise ValueError("Adresse de Home Assistant attendue sous la forme http://192.168.1.10:8123")
    v["ha_jeton"] = d.get("ha_jeton") or (anciens.get("ha_jeton") if v["ha_url"] else "") or ""
    if source == "mqtt" and not v["zlinky_mqtt_hote"]:
        raise ValueError("Indiquez le broker MQTT de Zigbee2MQTT")
    if source == "ha" and not (v["ha_url"] and v["ha_jeton"]):
        raise ValueError("Pour lire le ZLinky dans Home Assistant, indiquez son adresse et un jeton d'accès longue durée")
    if v["ha_url"] and not v["ha_jeton"]:
        raise ValueError("Indiquez le jeton d'accès longue durée de Home Assistant (ou laissez l'adresse vide)")
    return v


def enregistrer(chemin: str, valeurs: dict[str, Any]) -> None:
    """Fusion dans le fichier d'options (les autres options sont gardées), lisible par root seulement."""
    p = Path(chemin)
    opts = lire(chemin)
    opts.update(valeurs)
    tmp = p.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(opts, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    try:
        os.chmod(tmp, 0o600)
    except OSError:
        pass
    os.replace(tmp, p)


async def tester_mqtt(d: dict[str, Any], anciens: dict[str, Any], delai: float = 10) -> str:
    """Connexion au broker et attente d'un message du ZLinky sur le topic."""
    import aiomqtt

    src = smq.SourceMqtt.depuis_options({**anciens, **{k: v for k, v in d.items() if v not in (None, "")}})
    if not d.get("zlinky_mqtt_mot_de_passe"):
        src.mot_de_passe = anciens.get("zlinky_mqtt_mot_de_passe") or ""
    if not src.hote:
        raise ValueError("Indiquez le broker MQTT")
    tls = ssl.create_default_context() if src.tls else None
    async with aiomqtt.Client(hostname=src.hote, port=src.port, username=src.utilisateur or None,
                              password=src.mot_de_passe or None, tls_context=tls,
                              identifier=smq.identifiant("essai"), timeout=10) as c:
        await c.subscribe(src.topic)

        async def premier():
            async for m in c.messages:
                v = smq.lire(m.payload)
                if v:
                    return v
            return {}

        try:
            v = await asyncio.wait_for(premier(), timeout=delai)
        except asyncio.TimeoutError:
            return (f"Connecté à {src.hote}:{src.port}, mais aucun message du ZLinky sur « {src.topic} » en {delai:.0f} s : "
                    "vérifiez le topic (nom de l'appareil dans Zigbee2MQTT).")
    trouve = ", ".join(f"{k.upper()} {v[k]}" for k in ("ngtf", "ltarf", "easf01") if k in v)
    return f"ZLinky trouvé sur « {src.topic} » : {len(v)} valeurs ({trouve})."


async def tester_ha(url: str, jeton: str) -> str:
    """Connexion à l'API WebSocket de Home Assistant avec le jeton."""
    url = url.strip().rstrip("/")
    if not url.startswith(("http://", "https://")) or not jeton:
        raise ValueError("Adresse (http://…:8123) et jeton attendus")
    ws = ("ws" + url[4:]) + "/api/websocket"
    async with aiohttp.ClientSession() as s, s.ws_connect(ws) as w:
        await asyncio.wait_for(w.receive_json(), 10)
        await w.send_json({"type": "auth", "access_token": jeton})
        r = await asyncio.wait_for(w.receive_json(), 10)
    if r.get("type") != "auth_ok":
        raise ValueError("Jeton refusé par Home Assistant")
    return f"Connecté à Home Assistant {r.get('ha_version', '')}".strip() + "."
