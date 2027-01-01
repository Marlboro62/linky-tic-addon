"""Comparatif des offres : la consommation réelle d'une période, chiffrée au prix de chaque offre du catalogue.

Méthode (celle des comparateurs) : les prix **en vigueur aujourd'hui** de chaque offre, appliqués à la consommation
relevée sur la période (par défaut, les 12 derniers mois), plus l'abonnement de la puissance souscrite.

La consommation est d'abord ventilée, demi-heure par demi-heure, en catégories :
- dans les plages d'heures creuses de votre point de livraison (offres HC/HP), ou dans celles de Tempo (22 h – 6 h) ;
- semaine ou week-end, hiver (novembre à mars) ou été ;
- couleur Tempo du jour, et heure de pointe EJP (7 h – 1 h) ;
- plages fixes de Zen Estival (nuit 22 h – 7 h, journée 11 h – 18 h) et de l'option Flex
  (heures pleines 8 h – 13 h et 18 h – 20 h).
Chaque offre est ensuite chiffrée sur ces catégories. Approximations, signalées offre par offre :
- EJP, jours de pointe Flex et jours de pointe saisonniers : ce sont des jours mobiles, inconnus pour le passé ;
  ils sont pris égaux aux jours rouges Tempo (même logique : jours de forte tension, 22 par hiver) ;
- les plages d'heures creuses des offres HC/HP sont celles que vous indiquez (par défaut 22 h – 6 h).
"""

from __future__ import annotations

import bisect
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta, tzinfo
from typing import Any

from .catalogue_offres import LIBELLES_TYPES
from .tarifs import PARIS, est_heure_creuse_tempo

MOIS_HIVER = (11, 12, 1, 2, 3)
# Zen Estival (type SUPER_HC), conditions de vente EDF : super creuses en journée l'été et la nuit l'hiver,
# creuses dans l'autre plage, pleines le reste du temps.
NUIT_SUPER_HC = (time(22), time(7))
JOURNEE_SUPER_HC = (time(11), time(18))
# Option Flex de Zen Week-End, conditions de vente EDF : mêmes heures pleines tous les jours
PLEINES_FLEX = ((time(8), time(13)), (time(18), time(20)))


@dataclass(frozen=True)
class Cle:
    hc: bool  # dans les plages HC du point de livraison (offres HC/HP)
    hc_tempo: bool  # 22 h – 6 h
    week_end: bool
    hiver: bool
    couleur: str | None  # couleur Tempo du jour Tempo
    pointe_ejp: bool  # jour rouge, de 7 h à 1 h
    plage_super_hc: str = ""  # « nuit », « journee » ou "" (heures pleines)
    hc_flex: bool = False  # hors des heures pleines de l'option Flex


@dataclass
class Consommation:
    seaux: dict[Cle, float] = field(default_factory=dict)
    kwh: float = 0.0
    jours: int = 0
    debut: date | None = None
    fin: date | None = None
    demi_heures: int = 0
    ejp_reel: bool = False  # jours EJP du calendrier EDF (sinon : jours rouges Tempo)


def lire_plages(texte: str) -> list[tuple[time, time]]:
    """« 22:00-06:00 » ou « 01:30-07:30, 12:30-14:30 » → plages (début, fin), éventuellement à cheval sur minuit."""
    plages = []
    for morceau in (texte or "").replace(";", ",").split(","):
        morceau = morceau.strip().replace("h", ":").replace("H", ":")
        if not morceau:
            continue
        try:
            a, b = (x.strip() for x in morceau.split("-"))
            ta = time.fromisoformat(a if ":" in a and a[-1] != ":" else a.rstrip(":") + ":00")
            tb = time.fromisoformat(b if ":" in b and b[-1] != ":" else b.rstrip(":") + ":00")
        except ValueError:
            raise ValueError(f"Plage d'heures creuses illisible : « {morceau} » (attendu : 22:00-06:00)") from None
        if ta == tb:
            raise ValueError(f"Plage vide : « {morceau} »")
        plages.append((ta, tb))
    if not plages:
        raise ValueError("Indiquez au moins une plage d'heures creuses (par exemple 22:00-06:00)")
    return plages


def plages_distributeur(changements: Iterable[tuple[datetime, int]], tz: tzinfo, part: float = 0.7) -> str | None:
    """Plages d'heures creuses du distributeur, déduites de l'index distributeur du registre STGE (EASD01…04).

    changements : (instant, index) triés. Pour chaque jour, l'index en cours au milieu de chaque demi-heure est
    comparé à celui de 3 h 15 (toujours en heures creuses) ; une demi-heure est creuse si elle l'est au moins
    `part` des jours, ce qui écarte les valeurs fugaces (reconnexion du ZLinky). Résultat : « 22:00-06:00 »."""
    l = sorted(changements)
    if len(l) < 2:
        return None
    jours = sorted({c[0].astimezone(tz).date() for c in l})[1:-1]  # jours complets seulement
    if len(jours) < 3:
        return None
    instants = [c[0] for c in l]

    def index_a(t: datetime) -> int | None:
        i = bisect.bisect_right(instants, t) - 1
        return l[i][1] if i >= 0 else None

    creuses = [0] * 48
    for j in jours:
        ref = index_a(datetime.combine(j, time(3, 15), tz))
        if ref is None:
            continue
        for k in range(48):
            if index_a(datetime.combine(j, time(k // 2, 15 + 30 * (k % 2)), tz)) == ref:
                creuses[k] += 1
    hc = [n >= part * len(jours) for n in creuses]
    if all(hc) or not any(hc):
        return None
    # Plages contiguës, en tournant à partir d'une demi-heure pleine pour regrouper celles à cheval sur minuit
    debut = hc.index(False)
    plages, k0 = [], None
    for i in range(debut, debut + 49):
        k = i % 48
        if i < debut + 48 and hc[k]:
            k0 = k if k0 is None else k0
        elif k0 is not None:
            plages.append(f"{k0 // 2:02d}:{30 * (k0 % 2):02d}-{k // 2:02d}:{30 * (k % 2):02d}")
            k0 = None
    return ", ".join(plages)


def dans_plages(h: time, plages: Iterable[tuple[time, time]]) -> bool:
    return any((a <= h < b) if a < b else (h >= a or h < b) for a, b in plages)


def ventiler(demi_heures: Iterable[Mapping[str, Any]], plages: list[tuple[time, time]],
             ejp: set[date] | None = None) -> Consommation:
    """Lignes de courbe_30min (debut, kwh, couleur) → kWh par catégorie.

    `ejp` : jours EJP réels (calendrier EDF), sinon les jours rouges Tempo en tiennent lieu. Un jour EJP court de
    7 h à 1 h le lendemain."""
    c = Consommation(ejp_reel=ejp is not None)
    jours = set()
    for dh in demi_heures:
        kwh = dh.get("kwh")
        if kwh is None:
            continue
        debut: datetime = dh["debut"]
        local = debut.astimezone(PARIS)
        couleur = dh.get("couleur")
        cle = Cle(
            hc=dans_plages(local.time(), plages),
            hc_tempo=est_heure_creuse_tempo(debut),
            week_end=local.weekday() >= 5,
            hiver=local.month in MOIS_HIVER,
            couleur=couleur,
            pointe_ejp=(((local - timedelta(hours=1)).date() in ejp) if ejp is not None else couleur == "ROUGE")
            and not (1 <= local.hour < 7),
            plage_super_hc="nuit" if dans_plages(local.time(), [NUIT_SUPER_HC])
            else "journee" if dans_plages(local.time(), [JOURNEE_SUPER_HC]) else "",
            hc_flex=not dans_plages(local.time(), PLEINES_FLEX),
        )
        c.seaux[cle] = c.seaux.get(cle, 0.0) + float(kwh)
        c.kwh += float(kwh)
        c.demi_heures += 1
        jours.add(local.date())
    if jours:
        c.debut, c.fin, c.jours = min(jours), max(jours), len(jours)
    return c


# ---------------------------------------------------------------------- prix d'une catégorie selon le type d'offre

APPROXIMATIONS = {
    "EJP": "jours EJP pris égaux aux jours rouges Tempo",
    "FLEX": "jours de sobriété pris égaux aux jours rouges Tempo",
    "HC_HP": "plages HC indiquées",
    "HC_WEEKEND": "plages HC indiquées",
    "HC_NUIT_WEEKEND": "plages HC indiquées",
    "SEASONAL": "plages HC indiquées",
}


def prix(type_: str, v: Mapping[str, Any], k: Cle) -> float | None:
    """€/kWh TTC d'une catégorie pour une variante d'offre ; None si une couleur Tempo manque."""
    g = v.get
    if type_ == "BASE":
        return g("base_price")
    if type_ == "HC_HP":
        return g("hc_price") if k.hc else g("hp_price")
    if type_ == "BASE_WEEKEND":
        return g("base_price_weekend") if k.week_end else g("base_price")
    if type_ in ("HC_WEEKEND", "HC_NUIT_WEEKEND"):
        if k.week_end:
            return g("hc_price_weekend") if k.hc or type_ == "HC_NUIT_WEEKEND" else g("hp_price_weekend")
        return g("hc_price") if k.hc else g("hp_price")
    if type_ == "SEASONAL":
        if k.hiver:
            if not k.hc and k.couleur == "ROUGE" and g("peak_day_price"):
                return g("peak_day_price")
            return g("hc_price_winter") if k.hc else g("hp_price_winter")
        return g("hc_price_summer") if k.hc else g("hp_price_summer")
    if type_ == "TEMPO":
        if not k.couleur:
            return None
        nom = {"BLEU": "blue", "BLANC": "white", "ROUGE": "red"}[k.couleur]
        return g(f"tempo_{nom}_{'hc' if k.hc_tempo else 'hp'}")
    if type_ == "EJP":
        return g("ejp_peak") if k.pointe_ejp else g("ejp_normal")
    if type_ == "FLEX":
        categorie = "sobriete" if k.couleur == "ROUGE" else "normal"
        return g(f"flex_{categorie}_{'hc' if k.hc_flex else 'hp'}")
    if type_ == "SUPER_HC":
        saison, super_creuse = ("winter", "nuit") if k.hiver else ("summer", "journee")
        poste = "hp" if not k.plage_super_hc else "hsc" if k.plage_super_hc == super_creuse else "hc"
        return g(f"{poste}_price_{saison}")
    return None


def chiffrer(type_: str, variante: Mapping[str, Any], conso: Consommation) -> tuple[float, float] | None:
    """(coût de l'énergie, kWh chiffrés) ; None si un prix manque pour une partie de la consommation."""
    cout = 0.0
    for k, kwh in conso.seaux.items():
        p = prix(type_, variante, k)
        if p is None:
            if kwh > 0:
                return None
            continue
        cout += kwh * float(p)
    return cout, conso.kwh


# ---------------------------------------------------------------------- classement


def offres_en_vigueur(catalogue: Mapping[str, Any], jour: date) -> list[tuple[str, dict]]:
    """(fournisseur, offre) : la grille en vigueur de chaque offre (nom et type), au jour donné."""
    j = jour.isoformat()
    out = []
    for f in catalogue.get("fournisseurs", []):
        retenues: dict[tuple[str, str], dict] = {}
        for o in f.get("offers", []):
            if o.get("deprecated") or not o.get("power_variants"):
                continue
            if (o.get("valid_from") or "0000") > j or (o.get("valid_until") and o["valid_until"] < j):
                continue
            cle = (o["offer_name"].casefold(), o["offer_type"])
            if cle not in retenues or (o.get("valid_from") or "") > (retenues[cle].get("valid_from") or ""):
                retenues[cle] = o
        out += [(f["provider_name"], o) for o in retenues.values()]
    return out


def comparer(conso: Consommation, offres: Iterable[tuple[str, dict]], puissance: int,
             actuel: Mapping[str, Any] | None = None, grille_actuelle: Mapping[str, Any] | None = None,
             type_grille: str = "TEMPO") -> dict[str, Any]:
    """Coût de chaque offre sur la période, classé du moins cher au plus cher, et écart avec le contrat actuel.

    `actuel` : contrat appliqué (fournisseur, offre, type) ; `grille_actuelle` : variante (de type `type_grille`) saisie à la main
    (prix et abonnement en vigueur), utilisée si le contrat actuel n'est pas dans le catalogue."""
    mois = conso.jours / (365.25 / 12) if conso.jours else 0
    lignes = []
    non_chiffrees = 0
    for fournisseur, o in offres:
        variante = next((v for v in o["power_variants"] if int(v.get("power_kva", 0)) == int(puissance)), None)
        if not variante or variante.get("subscription_price") is None:
            continue
        r = chiffrer(o["offer_type"], variante, conso)
        if r is None:
            non_chiffrees += 1
            continue
        energie, _ = r
        abonnement = float(variante["subscription_price"]) * mois
        lignes.append({
            "fournisseur": fournisseur, "offre": o["offer_name"], "type": o["offer_type"],
            "type_libelle": LIBELLES_TYPES.get(o["offer_type"], o["offer_type"]),
            "depuis": o.get("valid_from"), "abonnement_mois": float(variante["subscription_price"]),
            "energie": round(energie, 2), "abonnement": round(abonnement, 2), "total": round(energie + abonnement, 2),
            "par_mois": round((energie + abonnement) / mois, 2) if mois else None,
            "prix_moyen": round(energie / conso.kwh, 4) if conso.kwh else None,
            "approximation": None if o["offer_type"] == "EJP" and conso.ejp_reel else APPROXIMATIONS.get(o["offer_type"]),
            "url": o.get("offer_url"),
            "actuel": False,
        })
    ref = None
    if actuel:
        for l in lignes:
            if (l["fournisseur"].casefold() == str(actuel.get("fournisseur", "")).casefold()
                    and l["offre"].casefold() == str(actuel.get("offre", "")).casefold() and l["type"] == actuel.get("type")):
                l["actuel"] = True
                ref = l
                break
    if ref is None and grille_actuelle:
        r = chiffrer(type_grille, grille_actuelle, conso)
        if r:
            abonnement = float(grille_actuelle.get("subscription_price") or 0) * mois
            ref = {"fournisseur": "Mon contrat", "offre": "grille saisie", "type": type_grille,
                   "type_libelle": LIBELLES_TYPES.get(type_grille, type_grille),
                   "depuis": None, "abonnement_mois": float(grille_actuelle.get("subscription_price") or 0),
                   "energie": round(r[0], 2), "abonnement": round(abonnement, 2), "total": round(r[0] + abonnement, 2),
                   "par_mois": round((r[0] + abonnement) / mois, 2) if mois else None,
                   "prix_moyen": round(r[0] / conso.kwh, 4) if conso.kwh else None, "approximation": None,
                   "url": None, "actuel": True}
            lignes.append(ref)
    lignes.sort(key=lambda l: l["total"])
    for rang, l in enumerate(lignes, 1):
        l["rang"] = rang
        if ref:
            l["ecart"] = round(l["total"] - ref["total"], 2)  # négatif : moins cher que le contrat actuel
            l["ecart_mois"] = round(l["ecart"] / mois, 2) if mois else None
            l["ecart_pct"] = round(100 * l["ecart"] / ref["total"], 1) if ref["total"] else None
    return {
        "periode": {"debut": conso.debut, "fin": conso.fin, "jours": conso.jours, "kwh": round(conso.kwh, 1),
                    "mois": round(mois, 2), "couverture": round(conso.demi_heures / (conso.jours * 48), 3) if conso.jours else 0},
        "puissance": puissance,
        "actuel": ref,
        "rang_actuel": ref["rang"] if ref else None,
        "offres": lignes,
        "non_chiffrees": non_chiffrees,
    }


def periode_defaut(aujourd_hui: date) -> tuple[date, date]:
    """Les 12 derniers mois complets jusqu'à hier."""
    fin = aujourd_hui - timedelta(days=1)
    return fin - timedelta(days=364), fin
