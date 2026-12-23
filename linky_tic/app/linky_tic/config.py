"""Options de l'add-on (/data/options.json), ou variables d'environnement pour un essai hors de Home Assistant."""

from __future__ import annotations

import json
import logging
import os
import re
from dataclasses import dataclass, field
from pathlib import Path

from .source_mqtt import SourceMqtt
from .tarifs import INDEX_TEMPO_DEFAUT

log = logging.getLogger(__name__)

ENTITES_DEFAUT = {
    "easf01": "sensor.lixee_easf01",
    "easf02": "sensor.lixee_easf02",
    "easf03": "sensor.lixee_easf03",
    "easf04": "sensor.lixee_easf04",
    "easf05": "sensor.lixee_easf05",
    "easf06": "sensor.lixee_easf06",
    "east": "sensor.lixee_east",
    "eait": "",
    "ltarf": "sensor.lixee_current_price",
    "ngtf": "sensor.lixee_current_tarif",
    "stge": "sensor.lixee_status_register",
    "smaxsn": "sensor.lixee_smaxsn",
    "smaxsn_1": "sensor.lixee_smaxsn_1",
    "sinsts": "sensor.lixee_sinsts",
    "ccasn": "sensor.lixee_ccasn",
    "pref": "sensor.lixee_pref",
    "prm": "sensor.lixee_site_id",
}

# Grandeurs numériques enregistrées dans la table releve
NUMERIQUES = ("easf01", "easf02", "easf03", "easf04", "easf05", "easf06", "east", "eait", "smaxsn", "smaxsn_1", "ccasn")
# Grandeurs textuelles enregistrées dans releve_texte
TEXTES = ("ltarf", "stge", "ngtf")
# Index dont HA garde des statistiques long terme (import de tout l'historique)
AVEC_STATISTIQUES = ("easf01", "easf02", "easf03", "easf04", "easf05", "easf06", "east", "eait")


@dataclass
class Config:
    entites: dict[str, str] = field(default_factory=lambda: dict(ENTITES_DEFAUT))
    nom_capteur: str = ""  # vide : sensor.tic_linky_<PRM>_consumption
    nb_jours: int = 31
    publier_capteur: bool = True
    publier_statistiques: bool = True
    puissance_souscrite_kva: float | None = None  # vide : lue dans PREF
    # Compteurs de production solaire (kWh) dans Home Assistant ; vide : panneaux du tableau de bord Énergie
    production: list[str] = field(default_factory=list)
    prm: str = ""  # saisi à la main, si la TIC ne le donne pas ; vide : lu dans l'entité PRM
    debug: bool = False
    # Catalogue des offres (dépôt public linky-tic-offres)
    url_catalogue: str = "https://raw.githubusercontent.com/Marlboro62/linky-tic-offres/main/catalogue.json"
    cache_catalogue: str = "/data/catalogue.json"
    dossier_sauvegardes: str = "/data/sauvegardes"
    # Couleur de demain publiée par RTE (open data), affichée avant que le compteur la reçoive à 20 h
    rte_tempo: bool = True
    page_appareils: bool = False  # page Consommation › Appareils (tableau Énergie de Home Assistant)
    # Signaux publics (Tempo, EJP, EcoWatt, carbone, état Enedis) ; clé RTE facultative pour la prévision EcoWatt
    signaux: bool = True
    rte_ecowatt_cle: str = ""
    # Mode démo : données fictives dans une base séparée, rien n'est lu ni écrit dans Home Assistant
    mode_demo: bool = False
    # Connexion à Home Assistant
    ha_ws: str = "ws://supervisor/core/websocket"
    ha_rest: str = "http://supervisor/core/api"
    ha_jeton: str = ""
    # Base
    dsn: str = ""
    port_web: int = 8099
    port_direct: int = 8100
    # Source des valeurs du ZLinky : « ha » (entités de Home Assistant) ou « mqtt » (Zigbee2MQTT, sans Home Assistant)
    # Option tarifaire : « auto » (lue dans NGTF), ou forcée : TEMPO, HC, BASE
    option_tarifaire: str = "auto"
    source: str = "ha"
    source_mqtt: SourceMqtt = field(default_factory=SourceMqtt)
    # Hors Home Assistant OS (conteneur LXC…) : pas de Supervisor ; réglages faits dans l'interface (assistant)
    autonome: bool = False
    configure: bool = True
    ha_url: str = ""
    chemin_options: str = "/data/options.json"
    correspondance: dict[str, tuple[str, str]] = field(default_factory=lambda: dict(INDEX_TEMPO_DEFAUT))

    def entite(self, grandeur: str) -> str | None:
        e = (self.entites.get(grandeur) or "").strip()
        return e or None

    def grandeur_de(self) -> dict[str, str]:
        """entity_id → grandeur"""
        return {e: g for g in self.entites if (e := self.entite(g))}


def lire_prm(valeur: object) -> str:
    """Numéro de point de livraison : 14 chiffres, espaces et points tolérés. Vide s'il manque, sinon ValueError."""
    s = re.sub(r"[\s.]", "", str(valeur or ""))
    if s and not re.fullmatch(r"[0-9]{14}", s):
        raise ValueError("PRM : 14 chiffres attendus, comme sur la facture")
    return s


def charger(chemin: str = "/data/options.json") -> Config:
    opts: dict = {}
    p = Path(os.environ.get("LINKY_TIC_OPTIONS", chemin))
    if p.exists():
        opts = json.loads(p.read_text(encoding="utf-8"))
    c = Config()
    for g in ENTITES_DEFAUT:
        if f"entite_{g}" in opts:
            c.entites[g] = opts[f"entite_{g}"] or ""
    c.production = [e for e in re.split(r"[\s,;]+", str(opts.get("entite_production") or "")) if e]
    c.nom_capteur = (opts.get("nom_capteur") or "").strip()
    c.nb_jours = max(7, min(365, int(opts.get("nb_jours", c.nb_jours))))
    c.publier_capteur = bool(opts.get("publier_capteur", True))
    c.publier_statistiques = bool(opts.get("publier_statistiques", True))
    kva = opts.get("puissance_souscrite_kva")
    c.puissance_souscrite_kva = float(kva) if kva not in (None, "", 0) else None
    try:
        c.prm = lire_prm(opts.get("prm"))
    except ValueError as e:
        log.warning("%s : option ignorée", e)
    c.debug = bool(opts.get("debug", False))
    c.url_catalogue = (opts.get("url_catalogue") or c.url_catalogue).strip()
    c.rte_tempo = bool(opts.get("rte_tempo", True))
    c.page_appareils = bool(opts.get("page_appareils", False))
    c.signaux = bool(opts.get("signaux", True))
    c.rte_ecowatt_cle = (opts.get("rte_ecowatt_cle") or "").strip()
    c.mode_demo = bool(opts.get("mode_demo", False))
    o = str(opts.get("option_tarifaire") or "auto").strip().upper()
    c.option_tarifaire = o if o in ("TEMPO", "HC", "BASE") else "auto"
    c.source = "mqtt" if str(opts.get("source") or "ha").strip().lower() == "mqtt" else "ha"
    c.source_mqtt = SourceMqtt.depuis_options(opts)
    c.cache_catalogue = os.environ.get("LINKY_TIC_CACHE_CATALOGUE", c.cache_catalogue)
    c.chemin_options = str(p)
    c.autonome = not os.environ.get("SUPERVISOR_TOKEN")
    # Hors Home Assistant OS, l'assistant de l'interface écrit « source » dans les options : tant qu'il manque,
    # Linky TIC attend sa configuration (pas de connexion à Home Assistant ni au broker)
    c.configure = not c.autonome or "source" in opts or bool(os.environ.get("HA_TOKEN"))
    c.ha_url = str(opts.get("ha_url") or "").strip().rstrip("/")
    if c.ha_url:
        c.ha_rest = f"{c.ha_url}/api"
        c.ha_ws = ("ws" + c.ha_url[4:] if c.ha_url.startswith("http") else c.ha_url) + "/api/websocket"
    c.ha_ws = os.environ.get("HA_WS") or c.ha_ws
    c.ha_rest = os.environ.get("HA_REST") or c.ha_rest
    c.ha_jeton = os.environ.get("HA_TOKEN") or os.environ.get("SUPERVISOR_TOKEN") or str(opts.get("ha_jeton") or "")
    c.dsn = os.environ.get("DATABASE_URL", "")
    c.port_web = int(os.environ.get("PORT_WEB", c.port_web))
    return c
