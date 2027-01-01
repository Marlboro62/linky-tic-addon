"""Catalogue des offres dans l'add-on : chargement, téléchargement quotidien, contributions locales,
historique des grilles d'un contrat, prompt du mode IA et lien de contribution GitHub.

Sources, de la moins à la plus prioritaire :
1. catalogue livré avec l'add-on (donnees/catalogue.json) ;
2. dernier catalogue téléchargé du dépôt public (/data/catalogue.json), s'il est plus récent ;
3. contributions appliquées localement (en attente de validation), fusionnées par-dessus.
"""

from __future__ import annotations

import json
import logging
from datetime import date
from importlib import resources
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

from .catalogue_offres import LIBELLES_TYPES, TYPES, assembler, avertissements_fusion, comparer, extraire_json, fusionner, grilles, reunir, slug, valider

log = logging.getLogger(__name__)

URL_CATALOGUE = "https://raw.githubusercontent.com/Marlboro62/linky-tic-offres/main/catalogue.json"
DEPOT = "https://github.com/Marlboro62/linky-tic-offres"
LONGUEUR_URL_MAX = 7500
# Avertissements qui décochent une offre par défaut : erreur probable de l'IA
SUSPECTS = ("recopie", "champs ignorés", "inversées", "abonnement plus bas", "type incohérent")  # au-delà, GitHub refuse le lien : le JSON est copié à la main


def catalogue_livre() -> dict:
    return reunir(json.loads((resources.files("linky_tic") / "donnees" / "catalogue.json").read_text(encoding="utf-8")))


def catalogue_valide(cat: Any) -> bool:
    return (isinstance(cat, dict) and isinstance(cat.get("fournisseurs"), list) and cat["fournisseurs"]
            and all(not valider(f)[0] for f in cat["fournisseurs"]))


class Catalogue:
    def __init__(self, cache: Path | None = None):
        self.cache = cache
        self.base = catalogue_livre()
        self.source = "livré avec l'add-on"
        if cache and cache.exists():
            try:
                c = reunir(json.loads(cache.read_text(encoding="utf-8")))
                if catalogue_valide(c) and c.get("genere_le", "") > self.base.get("genere_le", ""):
                    self.base, self.source = c, "téléchargé"
            except (ValueError, OSError):
                log.warning("Catalogue téléchargé illisible : catalogue livré utilisé")
        self.locales: list[dict] = []
        self.cat = self.base

    # ------------------------------------------------------------------ assemblage

    def appliquer_locales(self, locales: list[dict]) -> None:
        self.locales = locales
        par_slug = {f["slug"]: {k: v for k, v in f.items() if k != "slug"} for f in self.base["fournisseurs"]}
        for contribution in locales:
            s = slug(contribution["provider_name"])
            par_slug[s] = fusionner(par_slug.get(s), contribution)
        self.cat = assembler(list(par_slug.values()), self.base.get("genere_le", ""))

    def remplacer_base(self, nouveau: dict, source: str) -> None:
        self.base, self.source = nouveau, source
        self.appliquer_locales(self.locales)

    # ------------------------------------------------------------------ lecture

    def fournisseur(self, nom: str) -> dict | None:
        for f in self.cat["fournisseurs"]:
            if f["provider_name"].casefold() == nom.casefold() or f["slug"] == slug(nom):
                return f
        return None

    def resume(self) -> dict[str, Any]:
        jour = date.today().isoformat()
        out = []
        for f in self.cat["fournisseurs"]:
            actives = [o for o in f["offers"] if not o.get("valid_until") or o["valid_until"] >= jour]
            types: dict[str, int] = {}
            for o in actives:
                types[o["offer_type"]] = types.get(o["offer_type"], 0) + 1
            out.append({"nom": f["provider_name"], "slug": f["slug"], "grilles": len(f["offers"]),
                        "actives": len(actives), "types": types})
        return {"genere_le": self.base.get("genere_le"), "source": self.source, "contributions_locales": len(self.locales),
                "types": LIBELLES_TYPES, "fournisseurs": out}

    def offres(self, nom: str, type_: str | None = None, historique: bool = False) -> list[dict]:
        f = self.fournisseur(nom)
        if not f:
            return []
        jour = date.today().isoformat()
        return [o for o in f["offers"] if (not type_ or o["offer_type"] == type_)
                and (historique or not o.get("valid_until") or o["valid_until"] >= jour)]

    def historique_contrat(self, nom: str, offre: str, type_: str, puissance: int) -> list[dict]:
        """Grilles de l'offre choisie pour cette puissance ; avant sa première grille, celles des offres
        précédentes du même fournisseur et du même type (offre renommée : « Tarif Bleu » → « Tempo »)."""
        f = self.fournisseur(nom)
        if not f:
            return []
        cat = {"fournisseurs": [f]}
        chaine = [dict(g, offer_name=offre) for g in grilles(cat, f["provider_name"], offre, type_, puissance)]
        if not chaine:
            return []
        autres = []
        for o in f["offers"]:
            if o["offer_type"] == type_ and o["offer_name"].casefold() != offre.casefold() and o.get("valid_until"):
                for v in o["power_variants"]:
                    if v["power_kva"] == puissance:
                        autres.append({"valid_from": o.get("valid_from"), "valid_until": o["valid_until"],
                                       "offer_name": o["offer_name"], **v})
        debut = chaine[0]["valid_from"]
        for g in sorted(autres, key=lambda g: g["valid_until"], reverse=True):
            if debut and g["valid_until"] < debut:
                chaine.insert(0, g)
                debut = g["valid_from"]
                if not debut:
                    break
        return chaine

    # ------------------------------------------------------------------ contribution

    def prompt(self, nom: str) -> str:
        f = self.fournisseur(nom)
        connues = []
        if f:
            for o in f["offers"]:
                connues.append({k: o.get(k) for k in ("offer_name", "offer_type", "valid_from", "valid_until")}
                               | {"power_variants": o["power_variants"]})
        types = "\n".join(f"- **{t}** ({LIBELLES_TYPES[t]}) : {', '.join(c)}" for t, c in TYPES.items())
        return f"""Tu es un assistant spécialisé dans les tarifs d'électricité en France.

Je souhaite obtenir les grilles tarifaires actuelles du fournisseur « {nom} », pour le catalogue collectif Linky TIC.

## Méthode
- Compare plusieurs sources : site officiel du fournisseur, grilles tarifaires PDF, comparateurs (selectra.info, jechange.fr…).
- En cas de divergence, privilégie la grille officielle du fournisseur et ajoute un « warning » qui mentionne l'écart.
- Traite chaque offre séparément ; fais plusieurs recherches si le fournisseur propose beaucoup d'offres.

## Format JSON requis
{{
  "provider_name": "{nom}",
  "data_source": "source précise (ex. : grille PDF officielle, URL)",
  "extraction_date": "AAAA-MM-JJ",
  "offers": [
    {{
      "offer_name": "Nom de l'offre, sans puissance ni type",
      "offer_type": "TYPE",
      "valid_from": "AAAA-MM-JJ",
      "valid_until": "AAAA-MM-JJ ou null",
      "warning": "facultatif : incertitude ou remarque",
      "deprecated": false,
      "power_variants": [ {{ "power_kva": 6, "subscription_price": 12.34, "…champs de prix du type…": 0.1234 }} ]
    }}
  ]
}}

## Les types d'offres et leurs champs de prix obligatoires (€/kWh TTC)
{types}
`subscription_price` (abonnement mensuel TTC, €/mois) est obligatoire pour tous les types.
SEASONAL : uniquement pour un prix qui change avec la saison du calendrier (`summer` = avril à octobre, `winter` = novembre à mars).
FLEX : option Flex d'EDF, dont la catégorie de chaque jour (Normal, Sobriété, Bonus) est annoncée au jour le jour, comme Tempo : six prix `flex_normal_hc`, `flex_normal_hp`, `flex_sobriete_hc`, `flex_sobriete_hp`, `flex_bonus_hc`, `flex_bonus_hp`. Ne la range pas en SEASONAL.
SUPER_HC : uniquement pour Zen Estival d'EDF, qui a des heures super creuses (`hsc_…`) en plus des heures creuses et pleines, à horaires fixes : super creuses de 11 h à 18 h en été et de 22 h à 7 h en hiver, creuses dans l'autre de ces deux plages, pleines de 7 h à 11 h et de 18 h à 22 h ; été = avril à octobre, hiver = novembre à mars.
Une offre qui ne correspond à aucun type (prix dynamique, indexé sur le marché…) : ne pas l'inventer, ajouter un « warning ».

## Offres déjà connues pour « {nom} »
{json.dumps(connues, ensure_ascii=False, separators=(",", ":")) if connues else "Aucune."}

## Règles de comparaison
Ne retourne QUE ce qui n'est pas déjà connu :
- même offre, même type, mêmes prix et même période : ne pas l'inclure ;
- nouveaux tarifs pour une offre connue : nouvelle grille avec son `valid_from` ;
- offre connue sans `valid_until` qui n'existe plus : la renvoyer avec "deprecated": true, son `valid_until`, sans power_variants, et un « warning » ;
- offre renommée : nouveau nom, et « warning » avec l'ancien nom ;
- si tout est à jour, renvoie "offers": [] avec une explication.

## Règles générales
- Tous les prix TTC, séparateur décimal point, 6 décimales pour les kWh, 2 pour les abonnements.
- Toutes les puissances proposées (3, 6, 9, 12, 15, 18, 24, 30, 36 kVA, ou autres) ; attention aux paliers de prix et aux cellules fusionnées.
- Ne retire JAMAIS une puissance déjà connue, même si elle n'est plus proposée à la souscription (« en extinction ») : les clients existants la paient encore. Garde-la avec son prix, et signale-le dans le « warning ».
- Si une offre a plus de prix que son type n'en prévoit (plages supplémentaires, heures « super creuses » à d'autres horaires que ceux de SUPER_HC…), ne crée pas de champ : signale-le dans un « warning » et indique que l'offre ne correspond à aucun type.
- Ne confonds pas HT et TTC, ni le tarif réglementé avec le tarif du fournisseur ; HP est généralement plus cher que HC.
- N'invente aucune valeur : une colonne illisible donne un « warning ».

Avant le JSON, affiche un court résumé (offre, type, nombre de puissances), puis le JSON complet dans un bloc ```json.
"""

    def verifier(self, texte: str, nom_attendu: str | None = None, source: str = "",
                 selection: list[int] | None = None) -> dict[str, Any]:
        """Vérifie une contribution. `selection` : indices des offres retenues (toutes si None) ; les
        différences portent sur toutes les offres, avec « retenue » et « suspecte » pour les cases à cocher."""
        try:
            data = extraire_json(texte)
        except ValueError as e:
            return {"ok": False, "erreurs": [f"JSON illisible : {e}"], "avertissements": [], "differences": []}
        err, avert = valider(data, fournisseur_attendu=nom_attendu)
        res: dict[str, Any] = {"ok": not err, "erreurs": err, "avertissements": avert, "differences": [],
                               "fournisseur": data.get("provider_name") if isinstance(data, dict) else None}
        if err:
            return res
        differences = comparer(self.fournisseur(data["provider_name"]), data)
        res["avertissements"] = avertissements_fusion(differences) + avert
        for i, d in enumerate(differences):
            prefixe = f"offre {i + 1} ("
            d["index"] = i
            d["suspecte"] = any(a.startswith(prefixe) and any(m in a for m in SUSPECTS) for a in avert)
            d["retenue"] = (i in selection) if selection is not None else (d["etat"] != "identique" and not d["suspecte"])
        res["differences"] = differences
        retenues = [o for i, o in enumerate(data["offers"]) if differences[i]["retenue"]]
        res["contribution"] = {**data, "offers": retenues}
        res["retenues"] = len(retenues)
        if retenues:
            res.update(self.lien_issue(res["contribution"], source))
        return res

    @staticmethod
    def lien_issue(data: dict, source: str = "") -> dict[str, str | bool]:
        corps = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
        params = {"template": "contribution.yml", "title": f"[Offres] {data['provider_name']}",
                  "fournisseur": data["provider_name"], "source": source or data.get("data_source") or ""}
        sans_json = f"{DEPOT}/issues/new?{urlencode(params)}"
        complet = f"{DEPOT}/issues/new?{urlencode(params | {'offres': corps})}"
        trop_long = len(complet) > LONGUEUR_URL_MAX
        return {"issue_url": sans_json if trop_long else complet, "json_a_coller": trop_long, "json_compact": corps}
