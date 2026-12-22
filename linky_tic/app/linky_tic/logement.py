"""Étiquette énergie estimée du logement (A à G), d'après la consommation réelle. Ce n'est pas un DPE.

Le DPE officiel se calcule sur le bâti (isolation, système de chauffage…) et ne compte que cinq usages : chauffage, eau
chaude, refroidissement, éclairage et auxiliaires. Le Linky mesure toute l'électricité, sans distinguer les usages : ils
sont estimés ici, et les autres énergies (bois, gaz, fioul…) sont saisies par l'utilisateur.

Barème : arrêté du 31 mars 2021 (annexe 5), modifié par l'arrêté du 25 mars 2024 pour les logements jusqu'à 40 m².
Émissions de CO2 : arrêté du 31 mars 2021, NOR LOGL2107220A. Énergie primaire : 1 pour les combustibles ; électricité
1,9 depuis le 1er janvier 2026, 1,7 à partir du 1er janvier 2027.
"""

from __future__ import annotations

import calendar
import math
from collections.abc import Iterable, Mapping
from datetime import date, timedelta
from statistics import median
from typing import Any

CLASSES = "ABCDEFG"
COEFFICIENTS = ((date(2021, 7, 1), 2.3), (date(2026, 1, 1), 1.9), (date(2027, 1, 1), 1.7))

CO2_CHAUFFAGE, CO2_EAU, CO2_FROID, CO2_ECLAIRAGE, CO2_AUXILIAIRES, CO2_ELEC = 0.079, 0.065, 0.064, 0.069, 0.064, 0.064

# énergie : (nom, unité de saisie, kWh PCI par unité, kg CO2 par kWh PCI)
ENERGIES: dict[str, tuple[str, str, float, float | None]] = {
    "gaz": ("Gaz naturel", "kWh", 1 / 1.11, 0.227),  # la facture est en kWh PCS
    "fioul": ("Fioul", "litres", 9.97, 0.324),
    "petrole": ("Pétrole (poêle)", "litres", 9.6, 0.324),  # CO2 : « autres combustibles fossiles » de l'arrêté
    "gpl": ("Propane ou butane", "kg", 12.57, 0.272),
    "buches": ("Bois en bûches", "stères", 1600.0, 0.03),  # très variable : essence, humidité, longueur des bûches
    "granules": ("Granulés de bois", "kg", 4.6, 0.03),
    "reseau": ("Réseau de chaleur", "kWh", 1.0, None),  # CO2 propre à chaque réseau : à saisir
}
ELECTRIQUES = {"electrique": "Radiateurs ou plancher électriques", "pac": "Pompe à chaleur"}
EAU_ELECTRIQUE = {"cumulus": 800.0, "thermodynamique": 300.0, "solaire": 300.0}  # kWh par personne et par an
CHAUFFAGES = (*ELECTRIQUES, *ENERGIES)
EAUX = (*EAU_ELECTRIQUE, *ENERGIES)

ECLAIRAGE_M2, AUXILIAIRES_M2 = 2.0, 2.0  # kWh par m² et par an : éclairage ; ventilation, circulateurs
MOIS_CHAUFFE = frozenset({10, 11, 12, 1, 2, 3, 4, 5})
COUVERTURE_MIN = 0.9  # part des 365 jours qui doit être relevée

# Surface : seuils énergie (kWh/m²/an) puis climat (kg CO2/m²/an) des classes A à F ; interpolation entre deux lignes
SEUILS = {
    8: (146, 186, 386, 505, 622, 739, 11, 16, 44, 68, 90, 122), 9: (134, 174, 355, 464, 574, 685, 11, 16, 42, 65, 87, 118),
    10: (124, 164, 329, 428, 533, 640, 10, 15, 40, 62, 84, 115), 11: (117, 157, 311, 403, 503, 607, 10, 15, 39, 61, 82, 113),
    12: (112, 152, 296, 381, 478, 578, 9, 14, 38, 59, 81, 111), 13: (108, 148, 283, 363, 456, 554, 9, 14, 37, 58, 79, 110),
    14: (104, 144, 273, 348, 437, 532, 9, 14, 37, 58, 78, 108), 15: (100, 140, 263, 333, 421, 514, 8, 13, 36, 56, 76, 107),
    16: (97, 137, 255, 325, 412, 504, 8, 13, 35, 55, 76, 106), 17: (95, 135, 248, 318, 404, 496, 8, 13, 35, 55, 75, 105),
    18: (92, 132, 241, 311, 397, 489, 8, 13, 34, 54, 75, 105), 19: (90, 130, 235, 305, 390, 482, 8, 13, 34, 54, 74, 105),
    20: (88, 128, 230, 300, 385, 476, 8, 13, 34, 54, 74, 104), 21: (87, 127, 225, 295, 380, 471, 8, 13, 33, 53, 74, 104),
    22: (85, 125, 221, 291, 375, 466, 7, 12, 33, 53, 73, 103), 23: (84, 124, 217, 287, 371, 462, 7, 12, 33, 53, 73, 103),
    24: (82, 122, 214, 284, 367, 458, 7, 12, 33, 53, 73, 103), 25: (81, 121, 210, 280, 363, 454, 7, 12, 32, 52, 73, 103),
    26: (80, 120, 207, 277, 360, 451, 7, 12, 32, 52, 72, 103), 27: (79, 119, 204, 274, 357, 447, 7, 12, 32, 52, 72, 102),
    28: (78, 118, 202, 272, 354, 444, 7, 12, 32, 52, 72, 102), 29: (77, 117, 199, 269, 351, 442, 7, 12, 32, 52, 72, 102),
    30: (76, 116, 197, 267, 349, 439, 7, 12, 32, 52, 72, 102), 31: (76, 116, 195, 265, 346, 437, 7, 12, 31, 51, 72, 102),
    32: (75, 115, 193, 263, 344, 434, 7, 12, 31, 51, 71, 101), 33: (74, 114, 191, 261, 342, 432, 7, 12, 31, 51, 71, 101),
    34: (74, 114, 189, 259, 340, 430, 7, 12, 31, 51, 71, 101), 35: (73, 113, 188, 258, 338, 428, 7, 12, 31, 51, 71, 101),
    36: (72, 112, 186, 256, 337, 427, 7, 12, 31, 51, 71, 101), 37: (72, 112, 185, 255, 335, 425, 7, 12, 31, 51, 71, 101),
    38: (71, 111, 183, 253, 333, 423, 7, 12, 31, 51, 71, 101), 39: (71, 111, 182, 252, 332, 422, 7, 12, 31, 51, 71, 101),
    40: (70, 110, 180, 250, 330, 420, 6, 11, 30, 50, 70, 100),
}


def seuils(surface: float, montagne: bool = False) -> tuple[list[float], list[float]]:
    """Seuils énergie et climat. `montagne` : plus de 800 m d'altitude dans les zones H1b, H1c et H2d."""
    s = min(40.0, max(8.0, surface))
    bas = int(s)
    haut = min(40, bas + 1)
    v = [a + (b - a) * (s - bas) for a, b in zip(SEUILS[bas], SEUILS[haut], strict=True)]
    if montagne:  # seules les limites des classes E et F changent : même écart à toutes les surfaces du tableau
        v[4] += 60
        v[5] += 80
        v[10] += 10
        v[11] += 10
    return v[:6], v[6:]


def rang(valeur: float, limites: list[float]) -> int:
    """0 (A) à 6 (G), sur la valeur arrondie à l'entier inférieur comme dans l'arrêté."""
    return sum(math.floor(valeur + 1e-9) >= x for x in limites)


def coefficient(jour: date) -> float:
    retenu = COEFFICIENTS[0][1]
    for debut, c in COEFFICIENTS:
        if debut <= jour:
            retenu = c
    return retenu


def _nombre(d: Mapping[str, Any], cle: str, nom: str, mini: float, maxi: float, vide: float | None = None) -> float | None:
    brut = str(d.get(cle) if d.get(cle) is not None else "").strip().replace(" ", "").replace("\u202f", "").replace(",", ".")
    if not brut:
        return vide
    try:
        v = float(brut)
    except ValueError:
        raise ValueError(f"{nom} : nombre attendu") from None
    if not mini <= v <= maxi:  # refuse aussi NaN
        raise ValueError(f"{nom} : entre {mini:g} et {maxi:g}")
    return v


def valider(d: Mapping[str, Any]) -> dict[str, Any]:
    """Description du logement saisie par l'utilisateur. ValueError avec un message clair si elle ne convient pas."""
    surface = _nombre(d, "surface", "Surface", 5, 2000)
    if surface is None:
        raise ValueError("Indiquez la surface habitable")
    chauffage, appoint, eau = (str(d.get(k) or "") for k in ("chauffage", "appoint", "eau"))
    if chauffage not in CHAUFFAGES:
        raise ValueError("Choisissez le chauffage principal")
    if appoint and appoint not in CHAUFFAGES:
        raise ValueError("Chauffage d'appoint inconnu")
    if eau not in EAUX:
        raise ValueError("Choisissez la production d'eau chaude")
    r: dict[str, Any] = {
        "surface": surface, "personnes": int(_nombre(d, "personnes", "Nombre d'occupants", 1, 20, 2) or 2),
        "chauffage": chauffage, "appoint": "" if appoint == chauffage else appoint, "eau": eau,
        "climatisation": d.get("climatisation") is True, "montagne": d.get("montagne") is True,
        "a_retirer": _nombre(d, "a_retirer", "Véhicule électrique, piscine…", 0, 100000, 0.0),
        "eau_kwh": _nombre(d, "eau_kwh", "Consommation de l'eau chaude", 0, 20000),
        "co2_reseau": _nombre(d, "co2_reseau", "CO₂ du réseau de chaleur", 0, 1000),
    }
    q = d.get("quantites") if isinstance(d.get("quantites"), Mapping) else {}
    r["quantites"] = {e: v for e in ENERGIES if (v := _nombre(q, e, ENERGIES[e][0], 0, 1_000_000)) is not None}
    return r


def combustibles(l: Mapping[str, Any]) -> list[str]:
    """Énergies autres que l'électricité utilisées pour le chauffage ou l'eau chaude."""
    return [e for e in ENERGIES if e in (l["chauffage"], l["appoint"], l["eau"])]


def annee(jours: Iterable[Mapping[str, Any]], debut: date, fin: date, climatisation: bool = False) -> dict[str, Any] | None:
    """Électricité d'une année : total, part de base, supplément des mois de chauffe et de l'été. None s'il manque trop de jours.

    La base est la journée type de l'été, où rien ne chauffe. Le supplément se compte mois par mois, pour que les jours
    d'absence et les jours chargés se compensent. Les jours manquants valent la moyenne de leur mois.
    """
    n_jours = (fin - debut).days + 1
    par_mois: dict[int, list[float]] = {}
    ete: list[float] = []
    for j in jours:
        if j.get("total_kwh") is None or not debut <= j["jour"] <= fin:
            continue
        v = float(j["total_kwh"])
        par_mois.setdefault(j["jour"].month, []).append(v)
        if 6 <= j["jour"].month <= 9:
            ete.append(v)
    releves = sum(map(len, par_mois.values()))
    attendus: dict[int, int] = {}
    for i in range(n_jours):
        m = (debut + timedelta(days=i)).month
        attendus[m] = attendus.get(m, 0) + 1
    if releves < COUVERTURE_MIN * n_jours or any(len(par_mois.get(m, ())) < n / 2 for m, n in attendus.items()):
        return None
    mois = {m: sum(par_mois[m]) / len(par_mois[m]) * n for m, n in attendus.items()}
    ete.sort()
    base = ete[len(ete) // 4] if climatisation else median(ete)  # climatisation : les jours frais donnent la base
    plus = {m: max(0.0, kwh - base * attendus[m]) for m, kwh in mois.items()}
    return {"total": sum(mois.values()), "base_jour": base, "jours": releves,
            "hiver": sum(v for m, v in plus.items() if m in MOIS_CHAUFFE),
            "ete": sum(v for m, v in plus.items() if m not in MOIS_CHAUFFE)}


def usages(l: Mapping[str, Any], a: Mapping[str, Any]) -> dict[str, float]:
    """Partage estimé de l'électricité entre les usages du DPE et le reste (électroménager, cuisson, véhicule…)."""
    total = a["total"]
    chauffage = a["hiver"] if l["chauffage"] in ELECTRIQUES or l["appoint"] in ELECTRIQUES else 0.0
    froid = a["ete"] if l["climatisation"] else 0.0
    reste = max(0.0, total - chauffage - froid - l["a_retirer"])
    if l["eau"] in EAU_ELECTRIQUE and l.get("eau_kwh") is not None:  # mesurée : remplace l'estimation par occupant
        eau = min(l["eau_kwh"], reste)
    else:
        eau = min(EAU_ELECTRIQUE.get(l["eau"], 0.0) * l["personnes"], 0.6 * reste)
    reste -= eau
    eclairage = min(ECLAIRAGE_M2 * l["surface"], reste / 2)
    auxiliaires = min(AUXILIAIRES_M2 * l["surface"], reste / 2)
    r = {"chauffage": chauffage, "eau": eau, "froid": froid, "eclairage": eclairage, "auxiliaires": auxiliaires}
    return {**r, "autres": max(0.0, total - sum(r.values()))}


def etiquette(l: Mapping[str, Any], elec_kwh: float, elec_co2: float, coef: float) -> dict[str, Any]:
    """Classe à partir de l'électricité retenue et des combustibles saisis : la moins bonne des deux notes, comme le DPE."""
    ep, co2 = elec_kwh * coef, elec_co2
    climat_connu = True
    for e in combustibles(l):
        kwh = l["quantites"].get(e, 0.0) * ENERGIES[e][2]
        ep += kwh
        facteur = ENERGIES[e][3]
        if facteur is None:
            facteur = l["co2_reseau"] / 1000 if l["co2_reseau"] is not None else None
        if facteur is None:
            climat_connu = False
        else:
            co2 += kwh * facteur
    s_energie, s_climat = seuils(l["surface"], l["montagne"])
    ep_m2, co2_m2 = ep / l["surface"], co2 / l["surface"]
    r_e, r_c = rang(ep_m2, s_energie), rang(co2_m2, s_climat) if climat_connu else None
    return {"classe": CLASSES[max(r_e, r_c or 0)], "energie_m2": math.floor(ep_m2 + 1e-9), "classe_energie": CLASSES[r_e],
            "co2_m2": math.floor(co2_m2 + 1e-9) if climat_connu else None,
            "classe_climat": CLASSES[r_c] if r_c is not None else None}


def _co2_usages(u: Mapping[str, float]) -> float:
    return (u["chauffage"] * CO2_CHAUFFAGE + u["eau"] * CO2_EAU + u["froid"] * CO2_FROID + u["eclairage"] * CO2_ECLAIRAGE
            + u["auxiliaires"] * CO2_AUXILIAIRES)


def _retenue(u: Mapping[str, float]) -> float:
    return sum(v for k, v in u.items() if k != "autres")


def bilan(l: Mapping[str, Any] | None, jours: list[Mapping[str, Any]], auj: date) -> dict[str, Any]:
    """Tout ce qu'affiche la page : logement saisi, étiquette des 12 derniers mois et années civiles précédentes."""
    res: dict[str, Any] = {
        "logement": dict(l) if l else None, "etiquette": None,
        "energies": {k: {"nom": n, "unite": u} for k, (n, u, _, _) in ENERGIES.items()},
    }
    if not l:
        return {**res, "statut": "a_saisir"}
    fin = auj - timedelta(days=1)
    debut = fin - timedelta(days=364)
    a = annee(jours, debut, fin, l["climatisation"])
    releves = sum(1 for j in jours if debut <= j["jour"] <= fin and j.get("total_kwh") is not None)
    res.update(debut=debut, fin=fin, jours=releves, jours_min=math.ceil(COUVERTURE_MIN * 365), manque=[])
    if a is None:
        return {**res, "statut": "historique"}
    u = usages(l, a)
    coef = coefficient(auj)
    s_energie, s_climat = seuils(l["surface"], l["montagne"])
    res.update(coefficient=coef, electricite=round(a["total"]), usages={k: round(v) for k, v in u.items()},
               supplement_hiver=round(a["hiver"]), seuils={"energie": s_energie, "climat": s_climat},
               combustibles=[{"cle": e, "nom": ENERGIES[e][0], "unite": ENERGIES[e][1], "quantite": l["quantites"].get(e),
                              "kwh": round(l["quantites"].get(e, 0) * ENERGIES[e][2])} for e in combustibles(l)],
               annees=_annees(l, jours, auj, coef))
    # Une énergie déclarée sans quantité fausserait la note : pas de lettre plutôt qu'une lettre trop belle
    res["manque"] = [ENERGIES[e][0] for e in combustibles(l) if not l["quantites"].get(e)]
    if res["manque"]:
        return {**res, "statut": "quantites"}
    res["etiquette"] = etiquette(l, _retenue(u), _co2_usages(u), coef)
    res["tout_compris"] = etiquette(l, a["total"], _co2_usages(u) + u["autres"] * CO2_ELEC, coef)
    futurs = [(d, c) for d, c in COEFFICIENTS if d > auj]
    if futurs:
        res["prochain"] = {"le": futurs[0][0], "coefficient": futurs[0][1], **etiquette(l, _retenue(u), _co2_usages(u), futurs[0][1])}
    return {**res, "statut": "ok"}


def _annees(l: Mapping[str, Any], jours: list[Mapping[str, Any]], auj: date, coef: float) -> list[dict[str, Any]]:
    """Années civiles complètes, au coefficient d'aujourd'hui pour rester comparables. Classe seulement en tout électrique :
    les quantités de combustible ne sont connues que pour l'année en cours."""
    r = []
    seul = not combustibles(l)
    for an in sorted({j["jour"].year for j in jours if j["jour"].year < auj.year}, reverse=True)[:10]:
        a = annee(jours, date(an, 1, 1), date(an, 12, 31), l["climatisation"])
        if a is None:
            continue
        u = usages(l, a)
        e = etiquette(l, _retenue(u), _co2_usages(u), coef) if seul else None
        r.append({"annee": an, "electricite": round(a["total"]), "chauffage": round(u["chauffage"]),
                  "jours": a["jours"], "jours_annee": 366 if calendar.isleap(an) else 365,
                  "kwh_m2": round(a["total"] / l["surface"], 1), "classe": e["classe"] if e else None,
                  "energie_m2": e["energie_m2"] if e else None})
    return r
