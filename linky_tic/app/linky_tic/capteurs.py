"""Capteurs Home Assistant sans MQTT, à partir de la même liste d'entités que la découverte MQTT (mqtt_export.ENTITES).

- « rest » : l'add-on écrit lui-même les états par l'API de Home Assistant (POST /api/states). Rien à installer, mais ces
  entités n'ont pas d'identifiant unique et disparaissent au redémarrage de Home Assistant, jusqu'à la publication suivante.
- « yaml » : configuration « rest: » à coller dans Home Assistant, qui lit alors /api/capteurs/valeurs."""

from __future__ import annotations

import json
import re
import unicodedata
from collections.abc import Mapping
from typing import Any

from . import mqtt_export as mq

MODES = ("aucun", "mqtt", "rest", "yaml")
PREFIXE_DEFAUT = "linky_tic"
ORIGINE = "Linky TIC (sans MQTT)"  # attribut « origine » : reconnaît nos entités, celles des autres ne sont jamais touchées


def slug(texte: str) -> str:
    """« Consommation aujourd'hui » → « consommation_aujourd_hui », comme Home Assistant."""
    t = unicodedata.normalize("NFKD", texte).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "_", t).strip("_")


def valider_prefixe(p: Any) -> str:
    s = str(p or PREFIXE_DEFAUT).strip().lower()
    if not re.fullmatch(r"[a-z0-9]+(_[a-z0-9]+)*", s) or len(s) > 40:
        raise ValueError("Préfixe invalide : lettres minuscules, chiffres et « _ », par exemple linky_pac")
    return s


def valeur(contenu: Mapping[str, Any], sujet: str, champ: str, composant: str, options: str) -> Any:
    """Même valeur que le gabarit de la découverte MQTT ; None si elle est absente."""
    v: Any = contenu.get(sujet)
    for c in champ.split("."):
        v = v.get(c) if isinstance(v, Mapping) else None
    if composant == "binary_sensor":
        return None if v is None else bool(v)
    if "ouinon" in options.split():
        return None if v is None else "Oui" if v else "Non"
    if "statut" in options.split():
        return mq._LIBELLES_STATUT.get(v)
    return v


def _actives(entites: list[tuple]) -> list[tuple]:
    return [e for e in entites if "off" not in e[9].split()]


def etats(entites: list[tuple], contenu: Mapping[str, Any], prefixe: str = PREFIXE_DEFAUT) -> dict[str, tuple[Any, dict[str, Any]]]:
    """entité → (état, attributs) à écrire dans Home Assistant."""
    contenu = json.loads(mq._json(contenu))  # dates en texte
    out = {}
    for _cle, composant, sujet, nom, champ, unite, classe, etat, icone, options in _actives(entites):
        v = valeur(contenu, sujet, champ, composant, options)
        a: dict[str, Any] = dict(contenu.get(sujet) or {}) if "attr" in options.split() else {}
        a |= {k: x for k, x in (("unit_of_measurement", unite), ("device_class", classe), ("state_class", etat), ("icon", icone)) if x}
        a |= {"friendly_name": f"Linky TIC {nom}", "origine": ORIGINE}
        out[f"{composant}.{prefixe}_{slug(nom)}"] = ("unknown" if v is None else ("on" if v else "off") if isinstance(v, bool) else v, a)
    return out


def valeurs(entites: list[tuple], contenu: Mapping[str, Any]) -> dict[str, Any]:
    """{clé: valeur} de chaque entité, lu par la configuration YAML."""
    contenu = json.loads(mq._json(contenu))
    return {e[0]: valeur(contenu, e[2], e[4], e[1], e[9]) for e in _actives(entites)}


def yaml(entites: list[tuple], url: str, prefixe: str = PREFIXE_DEFAUT, intervalle: int = 60,
         jeton: str | None = None) -> str:
    """Configuration de l'intégration « rest » de Home Assistant : vrais capteurs, avec identifiant unique. Le PRM (donnée
    personnelle) n'y figure pas : ce texte est souvent partagé ; le préfixe distingue deux compteurs. `jeton` : clé de lecture, si
    l'interface a un mot de passe."""
    q = lambda s: json.dumps(s, ensure_ascii=False)  # noqa: E731 (chaîne JSON : aussi une chaîne YAML valide)
    nom_appareil = "Linky TIC" if prefixe == PREFIXE_DEFAUT else prefixe.replace("_", " ").capitalize()
    out = ["# Linky TIC : capteurs sans MQTT, générés par l'add-on (Réglages › Exports)", "rest:", f"  - resource: {q(url + '/api/capteurs/valeurs')}",
           f"    scan_interval: {intervalle}", "    timeout: 30"]
    if jeton:
        out += ["    headers:", f"      Authorization: {q('Bearer ' + jeton)}  # clé de lecture : ne la partagez pas"]
    for composant in ("sensor", "binary_sensor"):
        lignes = [e for e in _actives(entites) if e[1] == composant]
        if lignes:
            out.append(f"    {composant}:")
        for cle, _c, _s, nom, _ch, unite, classe, etat, icone, _o in lignes:
            v = f"value_json.{cle}"
            out += [f"      - name: {q(f'{nom_appareil} {nom}')}", f"        unique_id: {q(f'{prefixe}_{cle}')}",
                    f"        value_template: {q('{{ ' + v + ' }}')}",
                    f"        availability: {q('{{ value_json is defined and ' + v + ' is not none }}')}"]
            out += [f"        {k}: {q(x)}" for k, x in (("unit_of_measurement", unite), ("device_class", classe), ("state_class", etat), ("icon", icone)) if x]
    return "\n".join(out) + "\n"
