"""Export MQTT : toutes les informations de l'add-on publiées sur un broker (Mosquitto de Home Assistant ou autre).

Topics, en JSON, sous `<préfixe>/<PRM>/` (par défaut `linky_tic/<PRM>/`) :
- `etat`                      : en ligne, version, heure de publication ;
- `instantane`                : puissance, tarif et couleurs en cours, index du compteur ;
- `consommation/<période>`    : aujourd'hui, hier, semaine, mois, année (kWh, HC/HP, coût, puissance max) ;
- `consommation/7_jours`      : les 7 derniers jours ;
- `mensuel`                   : bilan du mois en cours face à la mensualité ;
- `reseau/<signal>`           : tempo, ejp, pp, ecowatt, carbone, enedis ;
- `comparatif`                : votre offre, son rang et les 5 offres les moins chères ;
- `prix`                      : grille Tempo en vigueur (BLEU, BLANC, ROUGE × HC, HP) et abonnement mensuel.

Découverte Home Assistant (facultative) : un appareil « Linky TIC » et ses entités, sous
`<préfixe de découverte>/<composant>/linky_tic_<PRM>/<entité>/config` (toujours conservés, retain).
"""

from __future__ import annotations

import asyncio
import json
import secrets
import ssl
from collections.abc import Mapping
from dataclasses import asdict, dataclass
from datetime import date, datetime
from typing import Any

PREFIXE_DEFAUT = "linky_tic"
PREFIXE_DECOUVERTE = "homeassistant"


@dataclass
class ConfigMqtt:
    actif: bool = False
    broker_ha: bool = True  # broker de Home Assistant (Mosquitto), identifiants fournis par le Supervisor
    hote: str = "core-mosquitto"
    port: int = 1883
    tls: bool = False
    utilisateur: str = ""
    mot_de_passe: str = ""
    prefixe: str = PREFIXE_DEFAUT
    qos: int = 0
    retain: bool = True
    intervalle: int = 5  # minutes
    decouverte: bool = True  # appareil et entités créés dans Home Assistant (découverte MQTT)
    prefixe_decouverte: str = PREFIXE_DECOUVERTE

    @classmethod
    def depuis(cls, d: Mapping[str, Any] | None) -> ConfigMqtt:
        d = dict(d or {})
        c = cls()
        for k in ("hote", "utilisateur", "mot_de_passe", "prefixe", "prefixe_decouverte"):
            if d.get(k) is not None:
                setattr(c, k, str(d[k]).strip())
        for k in ("actif", "broker_ha", "tls", "retain", "decouverte"):
            if k in d:
                setattr(c, k, bool(d[k]))
        for k, mini, maxi in (("port", 1, 65535), ("qos", 0, 2), ("intervalle", 1, 1440)):
            try:
                setattr(c, k, max(mini, min(maxi, int(d.get(k) if d.get(k) not in (None, "") else getattr(c, k)))))
            except (TypeError, ValueError):
                pass
        c.prefixe = c.prefixe.strip("/") or PREFIXE_DEFAUT
        c.prefixe_decouverte = c.prefixe_decouverte.strip("/") or PREFIXE_DECOUVERTE
        return c

    def public(self) -> dict[str, Any]:
        d = asdict(self)
        d["mot_de_passe"] = bool(self.mot_de_passe)
        return d


def _json(v: Any) -> str:
    def defaut(o: Any) -> Any:
        if isinstance(o, (date, datetime)):
            return o.isoformat()
        raise TypeError(type(o))
    return json.dumps(v, ensure_ascii=False, default=defaut, separators=(",", ":"))


def resume_jours(lignes: list[Mapping[str, Any]]) -> dict[str, Any]:
    """Somme d'une liste de jours (table jour)."""
    l = [r for r in lignes if r.get("total_kwh") is not None]
    def somme(k):
        vals = [r.get(k) for r in l if r.get(k) is not None]
        return round(sum(vals), 3) if vals else None
    pmax = [r for r in l if r.get("pmax_va")]
    m = max(pmax, key=lambda r: r["pmax_va"]) if pmax else None
    return {"jours": len(l), "kwh": somme("total_kwh"), "hc_kwh": somme("hc_kwh"), "hp_kwh": somme("hp_kwh"),
            "cout": round(somme("cout"), 2) if somme("cout") is not None else None,
            "pmax_va": m["pmax_va"] if m else None, "pmax_jour": m["jour"] if m else None}


def message_jour(r: Mapping[str, Any]) -> dict[str, Any]:
    return {k: r.get(k) for k in ("jour", "total_kwh", "hc_kwh", "hp_kwh", "cout", "couleur", "pmax_va", "pmax_heure")}


def topics(prm: str, prefixe: str, contenu: Mapping[str, Any]) -> list[tuple[str, str]]:
    """(topic, charge JSON) de chaque information disponible."""
    base = f"{prefixe}/{prm or 'inconnu'}"
    out = []
    for cle, valeur in contenu.items():
        if valeur is not None:
            out.append((f"{base}/{cle}", _json(valeur)))
    return out


def categorie(topic: str, prefixe: str) -> str:
    """Catégorie d'un topic pour le lecteur de messages : consommation, réseau, instantané…"""
    reste = topic[len(prefixe):].strip("/").split("/")
    if len(reste) < 2:
        return "autre"
    t = reste[1]
    return {"consommation": "Consommation", "reseau": "Réseau", "instantane": "Instantané", "mensuel": "Mensualité",
            "comparatif": "Comparatif", "etat": "État", "prix": "Prix", "production": "Production"}.get(t, "Autre")


# ---------------------------------------------------------------------- découverte Home Assistant

# (clé, composant, sous-topic, nom, champ JSON, unité, device_class, state_class, icône, options)
# options : "diag" (catégorie diagnostic), "off" (désactivée par défaut), "attr" (tout le message en attributs)
_V, _KWH, _EUR, _J = "VA", "kWh", "EUR", "jours"
ENTITES: list[tuple] = [
    # Compteur, en direct
    ("puissance_apparente", "sensor", "instantane", "Puissance apparente", "sinsts_va", _V, "apparent_power", "measurement", None, ""),
    ("puissance_max_jour", "sensor", "instantane", "Puissance max aujourd'hui", "smaxsn_va", _V, "apparent_power", "measurement", None, ""),
    ("puissance_active", "sensor", "instantane", "Puissance active (moyenne)", "ccasn_w", "W", "power", "measurement", None, ""),
    ("puissance_souscrite", "sensor", "instantane", "Puissance souscrite", "puissance_souscrite_kva", "kVA", "apparent_power", None, None, "diag"),
    ("tarif_en_cours", "sensor", "instantane", "Tarif en cours", "ltarf", None, None, None, "mdi:cash-clock", ""),
    # Prix TTC de la couleur et de l'heure en cours : « entité avec le prix actuel » du tableau de bord Énergie
    ("prix_kwh", "sensor", "instantane", "Prix du kWh en cours", "prix_kwh", "EUR/kWh", None, None, "mdi:currency-eur", ""),
    # Grille Tempo en vigueur (topic « prix ») et abonnement mensuel
    *[(f"prix_{c.lower()}_{t.lower()}", "sensor", "prix", f"Prix {c.lower()} {t}", f"{c}.{t}", "EUR/kWh", None, None,
       "mdi:currency-eur", "attr" if (c, t) == ("BLEU", "HC") else "")
      for c in ("BLEU", "BLANC", "ROUGE") for t in ("HC", "HP")],
    ("abonnement", "sensor", "prix", "Abonnement mensuel", "abonnement", _EUR, "monetary", None, "mdi:file-document-outline", ""),
    ("offre", "sensor", "instantane", "Offre du compteur", "ngtf", None, None, None, "mdi:file-document-outline", "diag"),
    ("couleur_aujourdhui", "sensor", "instantane", "Couleur Tempo aujourd'hui", "couleur_jour", None, None, None, "mdi:palette", ""),
    ("couleur_demain", "sensor", "instantane", "Couleur Tempo demain", "couleur_demain", None, None, None, "mdi:palette-outline", ""),
    ("index_total", "sensor", "instantane", "Index total", "east", _KWH, "energy", "total_increasing", None, ""),
    *[(f"index_{i:02d}", "sensor", "instantane", f"Index EASF{i:02d}", f"index.easf{i:02d}", _KWH, "energy", "total_increasing", None, "off")
      for i in range(1, 7)],
    ("taux_charge", "sensor", "instantane", "Taux de charge", "taux_charge", "%", None, "measurement", "mdi:gauge", ""),
    ("index_injection", "sensor", "instantane", "Index injection", "eait", _KWH, "energy", "total_increasing", "mdi:solar-power", "injection"),
    # Production injectée (panneaux solaires) et rachat : seulement si le compteur publie l'index d'injection
    ("production_aujourdhui", "sensor", "production", "Production injectée aujourd'hui", "aujourdhui", _KWH, "energy", "total_increasing", "mdi:solar-power", "injection attr"),
    ("production_hier", "sensor", "production", "Production injectée hier", "hier", _KWH, "energy", None, "mdi:solar-power", "injection"),
    ("production_mois", "sensor", "production", "Production injectée ce mois", "mois", _KWH, "energy", None, "mdi:solar-power", "injection"),
    ("production_annee", "sensor", "production", "Production injectée (année de contrat)", "annee", _KWH, "energy", None, "mdi:solar-power", "injection"),
    ("rachat_mois", "sensor", "production", "Revenu de la production ce mois", "revenu_mois", _EUR, "monetary", None, "mdi:cash-plus", "injection"),
    ("rachat_annee", "sensor", "production", "Revenu de la production (année de contrat)", "revenu_annee", _EUR, "monetary", None, "mdi:cash-plus", "injection"),
    ("prix_rachat", "sensor", "production", "Tarif de rachat", "prix_rachat", "EUR/kWh", None, None, "mdi:currency-eur", "injection"),
    ("tic_en_ligne", "binary_sensor", "instantane", "TIC en ligne", "tic_en_ligne", None, "connectivity", None, None, "diag"),
    ("tic_derniere", "sensor", "instantane", "Dernière valeur du ZLinky", "tic_derniere", None, "timestamp", None, None, "diag"),
    # Consommation
    ("conso_aujourdhui", "sensor", "consommation/aujourdhui", "Consommation aujourd'hui", "total_kwh", _KWH, "energy", "total_increasing", None, "attr"),
    ("conso_aujourdhui_hc", "sensor", "consommation/aujourdhui", "Consommation aujourd'hui HC", "hc_kwh", _KWH, "energy", "total_increasing", None, ""),
    ("conso_aujourdhui_hp", "sensor", "consommation/aujourdhui", "Consommation aujourd'hui HP", "hp_kwh", _KWH, "energy", "total_increasing", None, ""),
    ("cout_aujourdhui", "sensor", "consommation/aujourdhui", "Coût aujourd'hui", "cout", _EUR, "monetary", "total", None, ""),
    ("conso_hier", "sensor", "consommation/hier", "Consommation hier", "total_kwh", _KWH, "energy", None, None, "attr"),
    ("conso_hier_hc", "sensor", "consommation/hier", "Consommation hier HC", "hc_kwh", _KWH, "energy", None, None, ""),
    ("conso_hier_hp", "sensor", "consommation/hier", "Consommation hier HP", "hp_kwh", _KWH, "energy", None, None, ""),
    ("cout_hier", "sensor", "consommation/hier", "Coût hier", "cout", _EUR, "monetary", None, None, ""),
    ("couleur_hier", "sensor", "consommation/hier", "Couleur Tempo hier", "couleur", None, None, None, "mdi:palette", ""),
    *[(f"conso_{p}", "sensor", f"consommation/{p}", f"Consommation {n}", "kwh", _KWH, "energy", None, None, "attr")
      for p, n in (("semaine", "cette semaine"), ("mois", "ce mois"), ("annee", "cette année"))],
    *[(f"cout_{p}", "sensor", f"consommation/{p}", f"Coût {n}", "cout", _EUR, "monetary", None, None, "")
      for p, n in (("semaine", "cette semaine"), ("mois", "ce mois"), ("annee", "cette année"))],
    # Mensualité
    ("mois_total_estime", "sensor", "mensuel", "Facture estimée du mois", "total", _EUR, "monetary", None, "mdi:receipt-text", "attr"),
    ("mois_ecart", "sensor", "mensuel", "Écart avec la mensualité", "ecart", _EUR, "monetary", None, "mdi:scale-balance", ""),
    ("mensualite", "sensor", "mensuel", "Mensualité", "mensualite", _EUR, "monetary", None, "mdi:calendar-month", ""),
    ("mois_conso_estimee", "sensor", "mensuel", "Consommation estimée du mois", "kwh_estime", _KWH, "energy", None, None, ""),
    ("mois_statut", "sensor", "mensuel", "Mensualité : statut", "statut", None, None, None, "mdi:check-decagram", "statut"),
    ("solde_periode", "sensor", "periode", "Solde des mensualités", "solde", _EUR, "monetary", None, "mdi:scale-balance", "attr"),
    ("regularisation", "sensor", "periode", "Régularisation estimée", "regularisation_estimee", _EUR, "monetary", None, "mdi:cash-refund", ""),
    # Puissance souscrite
    ("puissance_conseil", "sensor", "puissance", "Puissance souscrite : conseil", "conseil", None, None, None, "mdi:lightning-bolt-circle", "attr"),
    ("puissance_jours_proches", "sensor", "puissance", "Jours proches de la puissance souscrite", "jours_proches", _J, None, None, "mdi:alert-circle-outline", ""),
    ("puissance_max_annee", "sensor", "puissance", "Puissance max sur un an", "max_va", _V, "apparent_power", None, None, ""),
    # Réseau
    ("tempo_bleus_restants", "sensor", "reseau/tempo", "Jours bleus restants", "restants.BLEU", _J, None, None, "mdi:calendar-blank", "attr"),
    ("tempo_blancs_restants", "sensor", "reseau/tempo", "Jours blancs restants", "restants.BLANC", _J, None, None, "mdi:calendar-blank-outline", ""),
    ("tempo_rouges_restants", "sensor", "reseau/tempo", "Jours rouges restants", "restants.ROUGE", _J, None, None, "mdi:calendar-alert", ""),
    ("tempo_part_rouges", "sensor", "reseau/tempo", "Jours ouvrés à venir en rouge", "part_rouges_pct", "%", None, None, "mdi:percent", ""),
    # « Oui » / « Non » : en capteur binaire sans classe, Home Assistant afficherait « Activé » / « Désactivé »
    ("ejp_aujourdhui", "sensor", "reseau/ejp", "Jour EJP aujourd'hui", "aujourdhui", None, None, None, "mdi:flash-alert", "attr ouinon"),
    ("ejp_demain", "sensor", "reseau/ejp", "Jour EJP demain", "demain", None, None, None, "mdi:flash-alert-outline", "ouinon"),
    ("ejp_restants", "sensor", "reseau/ejp", "Jours EJP restants", "saison.restants", _J, None, None, "mdi:calendar-alert", ""),
    ("pp_aujourdhui", "sensor", "reseau/pp", "Jour PP aujourd'hui", "aujourdhui", None, None, None, "mdi:transmission-tower", "attr"),
    ("pp_demain", "sensor", "reseau/pp", "Jour PP demain", "demain", None, None, None, "mdi:transmission-tower-export", ""),
    ("pp_apres_demain", "sensor", "reseau/pp", "Jour PP après-demain", "apres_demain", None, None, None, "mdi:transmission-tower-export", ""),
    ("rouge_annonce", "sensor", "instantane", "Prochain jour rouge annoncé", "rouge_annonce_jour", None, "date", None, "mdi:calendar-alert", "tempo"),
    ("pp_restants", "sensor", "reseau/pp", "Jours PP restants", "restants", _J, None, None, "mdi:calendar-alert", ""),
    ("ecowatt_aujourdhui", "sensor", "reseau/ecowatt", "EcoWatt aujourd'hui", "aujourdhui", None, None, None, "mdi:leaf-circle", "attr"),
    ("ecowatt_demain", "sensor", "reseau/ecowatt", "EcoWatt demain", "demain", None, None, None, "mdi:leaf-circle-outline", ""),
    ("carbone", "sensor", "reseau/carbone", "Intensité carbone", "actuel", "gCO2eq/kWh", None, "measurement", "mdi:molecule-co2", "attr"),
    ("carbone_fossile", "sensor", "reseau/carbone", "Part fossile", "fossile_pct", "%", None, "measurement", "mdi:factory", ""),
    ("enedis_en_service", "sensor", "reseau/enedis", "API Enedis en service", "en_service", None, None, None, "mdi:api", "attr"),
    # Comparatif
    ("comparatif_rang", "sensor", "comparatif", "Rang de mon offre", "rang_actuel", None, None, None, "mdi:podium", "attr"),
    ("comparatif_economie", "sensor", "comparatif", "Économie possible par an", "economie", _EUR, "monetary", None, "mdi:piggy-bank", ""),
    # Diagnostic
    ("version", "sensor", "etat", "Version de l'add-on", "version", None, None, None, "mdi:tag", "diag"),
    ("derniere_publication", "sensor", "etat", "Dernière publication", "publie_le", None, "timestamp", None, None, "diag"),
]

# Textes des états : jours PP et EcoWatt
_LIBELLES_PP = {"pp": "Jour PP", "non_pp": "Normal", "attente": "Non annoncé", "hors_pl": "Hors période"}
_LIBELLES_ECOWATT = {0: "Production décarbonée", 1: "Pas d'alerte", 2: "Système électrique tendu", 3: "Système électrique très tendu"}


_LIBELLES_STATUT = {"economie": "Économie", "normal": "Normal", "depassement": "Dépassement"}


def _gabarit(champ: str, composant: str, options: str = "") -> str:
    acces = "value_json" + "".join(f"[{c!r}]" if not c.isidentifier() else f".{c}" for c in champ.split("."))
    if composant == "binary_sensor":
        return "{{ 'ON' if (%s) else 'OFF' }}" % acces
    if "ouinon" in options.split():  # valeur absente : inconnu, pas « Non »
        return "{%% set v = %s | default(None) %%}{{ None if v is none else ('Oui' if v else 'Non') }}" % acces
    if "statut" in options.split():
        return "{{ %r.get(%s | default(None)) }}" % (_LIBELLES_STATUT, acces)
    return "{{ %s | default(None) }}" % acces


_NOMS_COULEURS = {"BLEU": "Bleu", "BLANC": "Blanc", "ROUGE": "Rouge"}


def nom_index(i: int, ngtf: str | None, option: str | None = None) -> tuple[str, bool]:
    """(nom, activée par défaut) de l'index EASF0i selon l'option du compteur (forcée, sinon lue dans NGTF) :
    « Index HC Bleu » en Tempo, « Index HC » / « Index HP » en heures creuses, « Index Base », sinon « Index EASF0i »."""
    from .tarifs import INDEX_PAR_OPTION, option_depuis_ngtf

    option = option or option_depuis_ngtf(ngtf)
    cle = f"easf{i:02d}"
    if option in INDEX_PAR_OPTION and cle in INDEX_PAR_OPTION[option]:
        couleur, tarif = INDEX_PAR_OPTION[option][cle]
        if option == "TEMPO":
            return f"Index {tarif} {_NOMS_COULEURS[couleur]}", True
        return ("Index Base" if option == "BASE" else f"Index {tarif}"), True
    return f"Index EASF{i:02d}", False


def entites(ngtf: str | None = None, avec_injection: bool = False, option: str | None = None) -> list[tuple]:
    """Entités à créer pour ce compteur (mêmes champs que ENTITES), selon son option tarifaire : liste commune à la
    découverte MQTT et aux capteurs sans MQTT (capteurs.py)."""
    from .tarifs import option_depuis_ngtf

    option_connue = option or option_depuis_ngtf(ngtf)  # inconnue : index nommés EASF0i, désactivés
    option = option_connue or "TEMPO"
    out = []
    for cle, composant, sujet, nom, champ, unite, classe, etat, icone, options in ENTITES:
        if "injection" in options and not avec_injection:
            continue
        if option != "TEMPO":
            # Base, HC/HP : une seule grille (« couleur » BLEU), pas de couleur de jour du compteur
            if cle in ("couleur_hier",) or options == "tempo" or cle.startswith(("prix_blanc", "prix_rouge")):
                continue
            if option == "BASE" and (cle.endswith(("_hc", "_hp")) and cle.startswith("conso_") or cle == "prix_bleu_hc"):
                continue
            if cle.startswith("prix_bleu_"):
                nom = "Prix Base" if option == "BASE" else f"Prix {cle[-2:].upper()}"
        if cle.startswith("index_") and cle[6:].isdigit():
            nom, active = nom_index(int(cle[6:]), ngtf, option_connue)
            options = "" if active else "off"
        out.append((cle, composant, sujet, nom, champ, unite, classe, etat, icone, options))
    return out


def decouverte(prm: str, cfg: ConfigMqtt, version: str | None = None, ngtf: str | None = None,
               avec_injection: bool = False, option: str | None = None) -> list[tuple[str, str]]:
    """Messages de découverte Home Assistant : un appareil « Linky TIC », ses capteurs et capteurs binaires.
    `ngtf` : offre lue sur le compteur (noms des index) ; `avec_injection` : index d'injection présent."""
    prm = prm or "inconnu"
    base, noeud = f"{cfg.prefixe}/{prm}", f"linky_tic_{prm}"
    appareil = {"identifiers": [noeud], "name": "Linky TIC", "manufacturer": "Enedis (TIC du Linky)",
                "model": "Compteur Linky", "serial_number": prm, "sw_version": version}
    dispo = {"availability_topic": f"{base}/etat", "availability_template": "{{ 'online' if value_json.en_ligne else 'offline' }}"}
    out = []
    for cle, composant, sujet, nom, champ, unite, classe, etat, icone, options in entites(ngtf, avec_injection, option):
        c: dict[str, Any] = {"name": nom, "unique_id": f"{noeud}_{cle}", "state_topic": f"{base}/{sujet}",
                             "value_template": _gabarit(champ, composant, options), "device": appareil,
                             "origin": {"name": "Linky TIC", "sw_version": version}, **dispo}
        if unite:
            c["unit_of_measurement"] = unite
        if classe:
            c["device_class"] = classe
        if etat:
            c["state_class"] = etat
        if icone:
            c["icon"] = icone
        if "diag" in options:
            c["entity_category"] = "diagnostic"
        if "off" in options:
            c["enabled_by_default"] = False
        if "attr" in options:
            c["json_attributes_topic"] = f"{base}/{sujet}"
        if classe == "monetary" or unite == _EUR:
            c["suggested_display_precision"] = 2
        elif unite == "EUR/kWh":
            c["suggested_display_precision"] = 4
        out.append((f"{cfg.prefixe_decouverte}/{composant}/{noeud}/{cle}/config", _json({k: v for k, v in c.items() if v is not None})))
    return out


def empreinte(config: list[tuple[str, str]], broker: str) -> str:
    """Empreinte des messages de découverte (et du broker) : ils ne sont republiés que si elle change."""
    import hashlib

    h = hashlib.sha256(broker.encode())
    for t, charge in config:
        h.update(t.encode() + b"|" + charge.encode() + b"|")
    return h.hexdigest()


def enrichir(contenu: dict[str, Any], aujourdhui: date) -> dict[str, Any]:
    """Champs simples ajoutés aux messages pour la découverte : statut PP et niveau EcoWatt du jour et du lendemain,
    économie possible du comparatif."""
    from datetime import timedelta

    j0, j1, j2 = (  # aujourd'hui, demain, après-demain
        (aujourdhui + timedelta(days=k)).isoformat() for k in range(3))
    inst = contenu.get("instantane")
    if isinstance(inst, dict):
        inst["rouge_annonce_jour"] = (inst.get("rouge_annonce") or {}).get("jour")
    tempo = contenu.get("reseau/tempo")
    if isinstance(tempo, dict):
        part = ((tempo.get("fin_de_saison") or {}).get("rouges") or {}).get("part")
        tempo["part_rouges_pct"] = round(part * 100) if isinstance(part, (int, float)) else None
    pp = contenu.get("reseau/pp")
    if isinstance(pp, dict):
        statuts = {j.get("jour"): j.get("statut") for j in pp.get("jours") or []}
        pp["aujourdhui"] = _LIBELLES_PP.get(statuts.get(j0)) if statuts.get(j0) else None
        pp["demain"] = _LIBELLES_PP.get(statuts.get(j1)) if statuts.get(j1) else None
        pp["apres_demain"] = _LIBELLES_PP.get(statuts.get(j2)) if statuts.get(j2) else None
    eco = contenu.get("reseau/ecowatt")
    if isinstance(eco, dict):
        niveaux = {j.get("jour"): j.get("niveau") for j in eco.get("jours") or []}
        eco["aujourdhui"] = _LIBELLES_ECOWATT.get(niveaux.get(j0))
        eco["demain"] = _LIBELLES_ECOWATT.get(niveaux.get(j1))
    comp = contenu.get("comparatif")
    if isinstance(comp, dict):
        meilleures = comp.get("moins_cheres") or []
        ecart = meilleures[0].get("ecart") if meilleures else None
        comp["economie"] = round(-ecart, 2) if isinstance(ecart, (int, float)) and ecart < 0 else 0.0
    return contenu


# ---------------------------------------------------------------------- client


def _client(cfg: ConfigMqtt, identifiant: str):
    import aiomqtt  # importé ici : l'add-on démarre même sans la bibliothèque

    tls = ssl.create_default_context() if cfg.tls else None
    return aiomqtt.Client(hostname=cfg.hote, port=cfg.port, username=cfg.utilisateur or None,
                          password=cfg.mot_de_passe or None, tls_context=tls, identifier=identifiant, timeout=15)


async def publier(cfg: ConfigMqtt, messages: list[tuple[str, str]], conserves: list[tuple[str, str]] = ()) -> int:
    """Publie d'abord `conserves` (découverte : toujours retain, une charge vide efface), puis `messages`. Le dernier
    part en QoS 1 au moins, et son accusé de réception est attendu : comme tout passe par la même connexion, dans
    l'ordre, les messages en QoS 0 sont alors bien partis avant la déconnexion."""
    tous = [(t, ch, True) for t, ch in conserves] + [(t, ch, cfg.retain) for t, ch in messages]
    if not tous:
        return 0
    # Identifiant propre à chaque connexion : deux clients du même nom se coupent mutuellement la connexion
    async with _client(cfg, f"linky-tic-{secrets.token_hex(3)}") as c:
        for i, (topic, charge, retain) in enumerate(tous):
            qos = max(1, cfg.qos) if i == len(tous) - 1 else cfg.qos
            await c.publish(topic, charge, qos=qos, retain=retain)
    return len(tous)


async def lire(cfg: ConfigMqtt, prm: str, silence: float = 1.0, maximum: float = 6.0) -> list[dict[str, Any]]:
    """Messages conservés (retain) sous le préfixe, tels que les voit un abonné : lecture jusqu'à `silence` secondes
    sans nouveau message (au plus `maximum` secondes)."""
    vus: dict[str, dict[str, Any]] = {}
    boucle = asyncio.get_running_loop()
    debut = boucle.time()
    dernier = [debut]
    async with _client(cfg, "linky-tic-lecteur") as c:
        await c.subscribe(f"{cfg.prefixe}/{prm or '+'}/#")
        debut_topic = f"{cfg.prefixe}/{prm}/" if prm else f"{cfg.prefixe}/"

        async def recevoir():
            async for m in c.messages:
                t = str(m.topic)
                if not t.startswith(debut_topic):  # certains brokers renvoient des messages conservés hors du filtre
                    continue
                texte = m.payload.decode("utf-8", "replace") if isinstance(m.payload, (bytes, bytearray)) else str(m.payload)
                vus[t] = {"topic": t, "categorie": categorie(t, cfg.prefixe), "charge": texte, "taille": len(texte)}
                dernier[0] = boucle.time()

        tache = asyncio.create_task(recevoir())
        try:
            while boucle.time() - debut < maximum and boucle.time() - dernier[0] < silence:
                await asyncio.sleep(0.1)
        finally:
            tache.cancel()
            try:
                await tache
            except (asyncio.CancelledError, Exception):  # noqa: BLE001
                pass
    return sorted(vus.values(), key=lambda m: (m["categorie"], m["topic"]))


async def dernier_etat(cfg: ConfigMqtt, prm: str, delai: float = 1.5) -> dict[str, Any] | None:
    """Message « etat » conservé par le broker ; None s'il n'y en a pas. Connexion à part : un broker qui refuse la lecture
    et coupe la connexion n'empêche pas de publier."""
    topic = f"{cfg.prefixe}/{prm or 'inconnu'}/etat"
    async with _client(cfg, f"linky-tic-{secrets.token_hex(3)}") as c:
        await c.subscribe(topic)

        async def premier() -> dict[str, Any] | None:
            async for m in c.messages:
                if str(m.topic) == topic:
                    d = json.loads(m.payload)
                    return d if isinstance(d, dict) else None
            return None

        try:
            return await asyncio.wait_for(premier(), delai)
        except TimeoutError:
            return None


async def tester(cfg: ConfigMqtt, prm: str) -> str:
    async with _client(cfg, "linky-tic-test") as c:
        await c.publish(f"{cfg.prefixe}/{prm or 'inconnu'}/test", _json({"test": datetime.now().isoformat()}), qos=cfg.qos)
    return f"Connecté à {cfg.hote}:{cfg.port}{' (TLS)' if cfg.tls else ''} : publication autorisée"
