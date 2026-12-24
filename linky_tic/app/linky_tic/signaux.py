"""Signaux publics du réseau électrique, lus directement à la source (sans intégration Home Assistant) :

- **Tempo** (RTE, open data, sans clé) : couleur de chaque jour de la saison, jours utilisés et restants ;
- **EJP** (EDF, API du site particulier.edf.fr, non documentée) : calendrier des jours EJP des 12 derniers mois,
  aujourd'hui, demain, jours tirés et restants de la saison ;
- **EcoWatt** (RTE) : signal heure par heure. Sans clé, l'open data ODRÉ donne les jours passés ; avec une clé
  gratuite de l'API RTE « Ecowatt » (data.rte-france.com), la prévision des 4 prochains jours ;
- **Intensité carbone** (RTE éCO2mix, open data ODRÉ, sans clé) : gCO₂eq/kWh du réseau français et part
  d'énergies fossiles, au quart d'heure ;
- **État des services Enedis** (page DataHub « État des services ») : API Data Connect de production ;
- **Jours PP** (RTE, signaux PP du mécanisme de capacité, API publique de services-rte.fr) : périodes de pointe,
  22 jours ouvrés par an du 1er novembre au 31 mars.
"""

from __future__ import annotations

import base64
import html
import re
from collections.abc import Mapping
from datetime import UTC, date, datetime, timedelta
from typing import Any

import aiohttp

from .rte import lire_tempo
from .tarifs import PARIS

UA = {"User-Agent": "linky-tic (Home Assistant)", "Accept": "application/json, text/plain, */*"}
TIMEOUT = aiohttp.ClientTimeout(total=30)

URL_TEMPO_SAISON = "https://www.services-rte.com/cms/open_data/v1/tempo?season={saison}"
URL_EDF = "https://api-commerce.edf.fr/commerce/activet/v1"
ENTETES_EDF = {"Situation-Usage": "Jours Effacement", "Application-Origine-Controlee": "site_RC"}
URL_ODRE = "https://odre.opendatasoft.com/api/explore/v2.1/catalog/datasets/{jeu}/records"
URL_RTE_TOKEN = "https://digital.iservices.rte-france.com/token/oauth/"
URL_RTE_ECOWATT = "https://digital.iservices.rte-france.com/open_api/ecowatt/v5/signals"
URL_MONECOWATT = "https://monecowatt-data.s3.amazonaws.com/data{n}/{fichier}"
URL_ENEDIS = "https://datahub-enedis.fr/services-api/etat-des-services/"

NB_ROUGES, NB_BLANCS = 22, 43


async def _json(session: aiohttp.ClientSession, url: str, **kw) -> Any:
    async with session.get(url, timeout=TIMEOUT, **kw) as r:
        r.raise_for_status()
        return await r.json(content_type=None)


# ---------------------------------------------------------------------- Tempo : saison


def saison_tempo(jour: date) -> tuple[date, date, str]:
    """Saison Tempo du 1er septembre au 31 août : (début, fin, « 2026-2027 »)."""
    a = jour.year if jour.month >= 9 else jour.year - 1
    return date(a, 9, 1), date(a + 1, 8, 31), f"{a}-{a + 1}"


def paques(annee: int) -> date:
    """Dimanche de Pâques (calendrier grégorien, algorithme de Meeus)."""
    a, b, c = annee % 19, annee // 100, annee % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    mois = (h + l - 7 * m + 114) // 31
    return date(annee, mois, (h + l - 7 * m + 114) % 31 + 1)


def fetes(annee: int) -> dict[date, tuple[str, str, str]]:
    """Jours fériés nationaux en France métropolitaine : (symbole, texte du jour, texte de la veille)."""
    p = paques(annee)
    return {
        p + timedelta(days=1): ("🐣", "Lundi de Pâques", "Veille du lundi de Pâques"),
        p + timedelta(days=39): ("🕊️", "Jeudi de l'Ascension", "Veille de l'Ascension"),
        p + timedelta(days=50): ("🕊️", "Lundi de Pentecôte", "Veille du lundi de Pentecôte"),
        date(annee, 1, 1): ("🎉", f"Bonne année {annee} !", "Veille du jour de l'An"),
        date(annee, 5, 1): ("🌼", "Fête du Travail", "Veille de la fête du Travail"),
        date(annee, 5, 8): ("🇫🇷", "Victoire de 1945", "Veille du 8 mai, victoire de 1945"),
        date(annee, 7, 14): ("🎆", "Fête nationale", "Veille de la fête nationale"),
        date(annee, 8, 15): ("☀️", "Assomption", "Veille de l'Assomption"),
        date(annee, 11, 1): ("🍂", "Toussaint", "Veille de la Toussaint"),
        date(annee, 11, 11): ("🇫🇷", "Armistice de 1918", "Veille du 11 novembre, armistice de 1918"),
        date(annee, 12, 25): ("🎄", "Joyeux Noël !", "Veille de Noël"),
    }


def jours_feries(annee: int) -> set[date]:
    """Jours fériés nationaux en France métropolitaine."""
    return set(fetes(annee))


def texte_fete(jour: date) -> str | None:
    """Phrase d'accueil si le jour ou le lendemain est férié (« 🎄 Veille de Noël : demain est férié. »)."""
    demain, t = jour + timedelta(days=1), []
    if f := fetes(jour.year).get(jour):
        t.append(f"{f[0]} {f[1]} Aujourd'hui est férié." if f[1].endswith("!") else f"{f[0]} {f[1]} : aujourd'hui est férié.")
    if f := fetes(demain.year).get(demain):
        t.append(f"{f[0]} {f[2]} : demain est férié.")
    return " ".join(t) or None


def rouge_possible(j: date) -> bool:
    """Jour où un rouge peut tomber : du lundi au vendredi, du 1er novembre au 31 mars, hors jours fériés et, depuis le
    1er novembre 2026 (délibération CRE 2026-189), hors 24 et 31 décembre."""
    return ((j.month >= 11 or j.month <= 3) and j.weekday() < 5 and (j.month, j.day) not in ((12, 24), (12, 31))
            and j not in jours_feries(j.year))


# Rouges tirés depuis le 1er novembre, à la fin de chaque mois : (minimum, maximum) (délibération CRE 2026-189, figure 1)
CUMUL_ROUGES = {11: (0, 3), 12: (6, 6), 1: (13, 19), 2: (20, 22), 3: (22, 22)}


def couleurs_possibles(j: date, calendrier: Mapping[date, str]) -> list[str]:
    """Couleurs qu'un jour à venir peut encore prendre, d'après les règles et les jours déjà tirés de la saison :
    dimanche toujours bleu ; rouges limités à 22 par saison et au maximum cumulé de chaque mois ; blancs à 43."""
    d0, d1, _ = saison_tempo(j)
    tires = {k: c for k, c in calendrier.items() if d0 <= k <= d1}
    rouges = [k for k, c in tires.items() if c == "ROUGE"]
    out = ["BLEU"]
    if j.weekday() != 6 and sum(1 for c in tires.values() if c == "BLANC") < NB_BLANCS:
        out.append("BLANC")
    if rouge_possible(j) and len(rouges) < CUMUL_ROUGES[j.month][1]:
        out.append("ROUGE")
    return out


def _tirages(tempo: Mapping[str, Any] | None, pp: Mapping[str, Any] | None) -> tuple[dict[date, str], dict[date, str], dict[str, str]]:
    """Couleurs publiées par RTE, les mêmes complétées des rouges annoncés par un signal PP, et statuts PP par jour."""
    publiees = {date.fromisoformat(j): c for j, c in ((tempo or {}).get("calendrier") or {}).items()}
    statuts = {j["jour"]: j["statut"] for j in (pp or {}).get("jours") or []} | {j: "pp" for j in (pp or {}).get("jours_pp") or []}
    return publiees, {date.fromisoformat(j): "ROUGE" for j, s in statuts.items() if s == "pp"} | publiees, statuts


def _echeances(connus: Mapping[date, str], statuts: Mapping[str, str], jour: date) -> list[dict[str, Any]]:
    """Fins de mois à venir de la période des rouges : rouges tirés, minimum, maximum et jours où un rouge peut encore tomber.
    Vide hors période, ou s'il manque des couleurs passées (le compte des rouges serait faux)."""
    a = jour.year if jour.month >= 11 else jour.year - 1
    debut, fin = date(a, 11, 1), date(a + 1, 3, 31)
    if not debut <= jour <= fin:
        return []
    jours = [debut + timedelta(days=k) for k in range((fin - debut).days + 1)]
    if any(j < jour and rouge_possible(j) and j not in connus for j in jours):
        return []
    libres = [j for j in jours if j >= jour and rouge_possible(j) and j not in connus and statuts.get(j.isoformat()) != "non_pp"]
    out = []
    for mois, (mini, maxi) in CUMUL_ROUGES.items():
        f = (date(a + (mois < 11), mois, 28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
        if f >= jour:
            out.append({"fin": f, "tires": sum(1 for j, c in connus.items() if c == "ROUGE" and debut <= j <= f),
                        "mini": mini, "maxi": maxi, "libres": [j for j in libres if j <= f]})
    return out


def rouges_a_placer(tempo: Mapping[str, Any] | None, pp: Mapping[str, Any] | None, jour: date) -> dict[str, Any] | None:
    """Prochaine échéance des rouges : maximum du mois déjà atteint, sinon nombre qu'il reste à tirer pour le minimum."""
    _, connus, statuts = _tirages(tempo, pp)
    e = _echeances(connus, statuts, jour)
    if not e or e[0]["tires"] > e[0]["maxi"]:  # plus de rouges que la règle ne le permet (calendrier fictif de la démo)
        return None
    x = e[0] if e[0]["tires"] >= e[0]["maxi"] else next((x for x in e if x["tires"] < x["mini"]), None)
    if x is None or (x["tires"] < x["mini"] and not x["libres"]):
        return None
    return {"jusquau": x["fin"].isoformat(), "tires": x["tires"], "mini": x["mini"], "maxi": x["maxi"],
            "manque": max(0, x["mini"] - x["tires"]), "nombre_jours": len(x["libres"]),
            "jours": [j.isoformat() for j in x["libres"]] if len(x["libres"]) <= 6 else []}


def jours_a_venir(tempo: Mapping[str, Any] | None, pp: Mapping[str, Any] | None, jour: date, nombre: int = 14) -> list[dict[str, Any]]:
    """Aujourd'hui et les jours suivants : couleur publiée par RTE, sinon rouge annoncé par un signal PP, sinon couleurs
    encore possibles. Un jour PP est un jour rouge Tempo depuis le 1er novembre 2026 ; la couleur de RTE l'emporte.
    Rouge « attendu » : tous les jours restants sont nécessaires pour atteindre le minimum d'une fin de mois."""
    calendrier, connus, statuts = _tirages(tempo, pp)
    attendus = {j for e in _echeances(connus, statuts, jour) if e["mini"] - e["tires"] >= len(e["libres"]) for j in e["libres"]}
    out = []
    for k in range(nombre):
        j = jour + timedelta(days=k)
        couleur, statut = calendrier.get(j), statuts.get(j.isoformat())
        possibles = [couleur] if couleur else couleurs_possibles(j, connus)
        annonce = not couleur and statut == "pp"
        if annonce or j in attendus:
            possibles = ["ROUGE"]
        elif not couleur and statut == "non_pp":
            possibles = [c for c in possibles if c != "ROUGE"]
        out.append({"jour": j.isoformat(), "couleur": couleur, "possibles": possibles, "rouge_annonce": annonce,
                    "rouge_attendu": j in attendus, "pp": statut})
    return out


def rouge_annonce(jours: list[dict[str, Any]], jour: date) -> dict[str, Any] | None:
    """Premier jour rouge annoncé par un signal PP et pas encore publié en couleur : {"jour", "dans"} (en jours)."""
    for j in jours:
        if j["rouge_annonce"] and (dans := (date.fromisoformat(j["jour"]) - jour).days) > 0:
            return {"jour": j["jour"], "dans": dans}
    return None


def fin_de_saison(restants: Mapping[str, int], dernier_connu: date, fin_saison: date) -> dict[str, Any]:
    """Jours rouges et blancs restants face aux jours où ils peuvent encore tomber (règles Tempo de RTE) :
    rouge du lundi au vendredi, hors jours fériés, 24 et 31 décembre, du 1er novembre au 31 mars ; blanc tous les jours sauf le
    dimanche, jusqu'à la fin de la saison. Donne la part des jours possibles qui seront de cette couleur."""
    debut = dernier_connu + timedelta(days=1)
    fin_rouges = date(fin_saison.year, 3, 31)

    def jours(fin: date, possible) -> int:
        n, j = 0, debut
        while j <= fin:
            n += possible(j)
            j += timedelta(days=1)
        return n

    rouges_possibles = jours(fin_rouges, rouge_possible)
    blancs_possibles = jours(fin_saison, lambda j: j.weekday() != 6)

    def bilan(n: int, possibles: int, jours_semaine: int) -> dict[str, Any]:
        part = n / possibles if possibles else None
        return {"restants": n, "jours_possibles": possibles, "part": round(part, 3) if part is not None else None,
                "par_semaine": round(part * jours_semaine, 1) if part is not None else None}

    return {"a_partir_du": debut, "rouges": {**bilan(restants.get("ROUGE", 0), rouges_possibles, 5), "jusquau": fin_rouges},
            "blancs": {**bilan(restants.get("BLANC", 0), blancs_possibles, 6), "jusquau": fin_saison}}


def bilan_tempo(couleurs: Mapping[date, str], jour: date) -> dict[str, Any]:
    """Jours utilisés et restants de chaque couleur dans la saison du jour donné."""
    d0, d1, nom = saison_tempo(jour)
    de_la_saison = {j: c for j, c in couleurs.items() if d0 <= j <= d1}
    utilises = {c: sum(1 for v in de_la_saison.values() if v == c) for c in ("BLEU", "BLANC", "ROUGE")}
    total = (d1 - d0).days + 1
    restants = {"ROUGE": NB_ROUGES - utilises["ROUGE"], "BLANC": NB_BLANCS - utilises["BLANC"]}
    restants["BLEU"] = total - NB_ROUGES - NB_BLANCS - utilises["BLEU"]
    connus = [j for j in de_la_saison if j >= jour]
    return {"saison": nom, "debut": d0, "fin": d1, "utilises": utilises, "restants": restants,
            "fin_de_saison": fin_de_saison(restants, max(connus, default=jour), d1),
            "aujourdhui": couleurs.get(jour), "demain": couleurs.get(jour + timedelta(days=1)),
            "calendrier": {j.isoformat(): c for j, c in sorted(de_la_saison.items())}}


async def tempo(session: aiohttp.ClientSession, jour: date) -> dict[str, Any]:
    _, _, nom = saison_tempo(jour)
    couleurs = lire_tempo(await _json(session, URL_TEMPO_SAISON.format(saison=nom), headers=UA))
    return bilan_tempo(couleurs, jour)


# ---------------------------------------------------------------------- EJP (EDF)


def _date_edf(d: date) -> str:
    return f"{d.year}-{d.month}-{d.day}"


def lire_ejp(calendrier: Mapping[str, Any], saison: Mapping[str, Any] | None, jour: date) -> dict[str, Any]:
    jours: dict[date, bool] = {}
    for opt in (calendrier.get("content") or {}).get("options") or []:
        if opt.get("option") != "EJP":
            continue
        for e in opt.get("calendrier") or []:
            try:
                j = date.fromisoformat(e["dateApplication"])
            except (KeyError, ValueError):
                continue
            statut = str(e.get("statut", "")).upper()
            if statut in ("EJP", "NON_EJP"):
                jours[j] = statut == "EJP"
    s = (saison or {}).get("content") or []
    s = s[0] if s else {}
    nombre, tires = s.get("nombreJours"), s.get("nombreJoursTires")
    return {
        "aujourdhui": jours.get(jour), "demain": jours.get(jour + timedelta(days=1)),
        "saison": {"libelle": s.get("libelle"), "debut": s.get("premierJour"), "fin": s.get("dernierJour"),
                   "nombre": nombre, "tires": tires, "restants": nombre - tires if nombre is not None and tires is not None else None,
                   "etat": s.get("etat")},
        "jours_ejp": sorted(j.isoformat() for j, v in jours.items() if v),
        "connus_depuis": min(jours).isoformat() if jours else None,
    }


async def ejp(session: aiohttp.ClientSession, jour: date) -> dict[str, Any]:
    entetes = {**UA, **ENTETES_EDF}
    url = (f"{URL_EDF}/calendrier-jours-effacement?option=EJP&dateApplicationBorneInf={_date_edf(jour - timedelta(days=364))}"
           f"&dateApplicationBorneSup={_date_edf(jour + timedelta(days=1))}&identifiantConsommateur=src")
    cal = await _json(session, url, headers=entetes)
    try:
        saison = await _json(session, f"{URL_EDF}/saisons/search?option=EJP&dateReference={jour.isoformat()}", headers=entetes)
    except Exception:  # noqa: BLE001 (saison facultative)
        saison = None
    return lire_ejp(cal, saison, jour)


def jours_ejp(donnees: Mapping[str, Any] | None) -> set[date] | None:
    """Jours EJP connus (pour le comparatif), ou None si le calendrier EDF n'a pas été lu."""
    if not donnees or not donnees.get("connus_depuis"):
        return None
    return {date.fromisoformat(j) for j in donnees.get("jours_ejp", [])}


# ---------------------------------------------------------------------- EcoWatt


def lire_ecowatt_odre(donnees: Mapping[str, Any]) -> list[dict[str, Any]]:
    out = []
    for r in donnees.get("results") or []:
        try:
            out.append({"jour": r["date"][:10], "niveau": int(r["couleur_du_jour"]),
                        "heures": [int(r.get(f"h{h}") or 0) for h in range(24)],
                        "message": _texte_propre(r.get("message"))})
        except (KeyError, TypeError, ValueError):
            continue
    return sorted(out, key=lambda d: d["jour"])


def lire_ecowatt_rte(donnees: Mapping[str, Any]) -> list[dict[str, Any]]:
    out = []
    for s in donnees.get("signals") or []:
        heures = [0] * 24
        for v in s.get("values") or []:
            if 0 <= int(v.get("pas", -1)) < 24:
                heures[int(v["pas"])] = int(v.get("hvalue") or 0)
        out.append({"jour": str(s.get("jour", ""))[:10], "niveau": int(s.get("dvalue") or 0), "heures": heures,
                    "message": s.get("message")})
    return sorted(out, key=lambda d: d["jour"])


def _texte_propre(t: Any) -> str | None:
    """Messages ODRÉ parfois mal encodés (« dâ€™alerte ») : réparés quand c'est possible."""
    if not t:
        return None
    t = str(t)
    try:
        t = t.encode("cp1252").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        pass
    return t


_HEURES_LETTRES = {chr(ord("A") + k): k + 1 for k in range(24)}  # A = 1 h … X = 24 h


def _segments_monecowatt(signal: str) -> list[str]:
    """Un segment par jour : chaque « X » (fin de journée, 24 h) est suivi de la valeur du dernier créneau."""
    out, debut = [], 0
    for i, c in enumerate(signal):
        if c == "X":
            out.append(signal[debut:i + 2])
            debut = i + 2
    if signal[debut:]:
        out.append(signal[debut:])
    return out


def _heures_monecowatt(segment: str, niveau: int) -> list[int]:
    """Créneaux d'un jour : après le niveau du jour, une lettre (heure de fin) suivie du niveau du créneau."""
    heures, debut = [niveau] * 24, 0
    for i, c in enumerate(segment):
        if c in _HEURES_LETTRES and i + 1 < len(segment) and segment[i + 1].isdigit():
            fin = _HEURES_LETTRES[c]
            for h in range(debut, min(fin, 24)):
                heures[h] = int(segment[i + 1])
            debut = fin
    return heures


def lire_monecowatt(texte: str, aujourdhui: date) -> list[dict[str, Any]]:
    """Fichier du site monecowatt.fr (RTE) : « AAMMJJ|signal|message 0|message 1|message 2|message 3 ».
    Le signal couvre 4 jours à partir de sa date. Comme sur le site, un fichier ancien est décalé : les jours qui
    manquent sont « pas d'alerte » (publie=False)."""
    parties = texte.strip().split("|")
    d0 = date(2000 + int(parties[0][:2]), int(parties[0][2:4]), int(parties[0][4:6]))
    segments = _segments_monecowatt(parties[1].strip())
    if len(segments) < 4 or not all(seg[:1].isdigit() for seg in segments[:4]):
        raise ValueError(f"signal EcoWatt illisible : {parties[1]!r}")
    ecart = (aujourdhui - d0).days
    if ecart > 3:
        jours = [("1X1", False)] * 4
    elif ecart > 0:
        jours = [(seg, True) for seg in segments[ecart:4]] + [("1X1", False)] * ecart
    else:
        jours = [(seg, True) for seg in segments[:4]]
    messages = [m.strip() or None for m in parties[2:6]] + [None] * 4
    out = []
    for k, (seg, publie) in enumerate(jours):
        niveau = int(seg[0])
        out.append({"jour": (aujourdhui + timedelta(days=k)).isoformat(), "niveau": niveau,
                    "heures": _heures_monecowatt(seg, niveau),
                    "message": messages[niveau] if publie else "Pas d’alerte.", "publie": publie})
    return out


async def monecowatt(session: aiohttp.ClientSession, aujourdhui: date) -> tuple[list[dict[str, Any]], date]:
    """Prévision de J à J+3 lue comme le fait monecowatt.fr : numéro de version, puis fichier du signal."""
    import random

    n = random.randint(1, 100)  # le site répartit la lecture sur 100 copies identiques
    async with session.get(URL_MONECOWATT.format(n=n, fichier="ecowatt-version-2"), timeout=TIMEOUT, headers=UA) as r:
        r.raise_for_status()
        version = (await r.text()).strip()[:3]
    async with session.get(URL_MONECOWATT.format(n=n, fichier=f"app_signal_{version}"), timeout=TIMEOUT, headers=UA) as r:
        r.raise_for_status()
        texte = (await r.read()).decode("utf-8", "replace")
    d = texte.strip().split("|")[0]
    return lire_monecowatt(texte, aujourdhui), date(2000 + int(d[:2]), int(d[2:4]), int(d[4:6]))


async def ecowatt(session: aiohttp.ClientSession, cle_rte: str = "") -> dict[str, Any]:
    if cle_rte:
        cle = cle_rte.strip()
        if ":" in cle:  # « client_id:secret » plutôt que la clé déjà encodée
            cle = base64.b64encode(cle.encode()).decode()
        async with session.post(URL_RTE_TOKEN, headers={"Authorization": f"Basic {cle}"}, timeout=TIMEOUT) as r:
            r.raise_for_status()
            jeton = (await r.json(content_type=None))["access_token"]
        jours = lire_ecowatt_rte(await _json(session, URL_RTE_ECOWATT, headers={"Authorization": f"Bearer {jeton}"}))
        return {"source": "rte", "jours": jours, "prevision": True}
    # Sans clé : jours passés d'ODRÉ (open data, jusqu'à la veille) et prévision de monecowatt.fr (J à J+3)
    passes: list[dict[str, Any]] = []
    try:
        d = await _json(session, URL_ODRE.format(jeu="nouveau_signal_ecowatt") + "?order_by=date%20desc&limit=7", headers=UA)
        passes = lire_ecowatt_odre(d)
    except Exception:  # noqa: BLE001 (la prévision suffit)
        passes = []
    try:
        prevus, fichier = await monecowatt(session, datetime.now(PARIS).date())
    except Exception:  # noqa: BLE001 (monecowatt.fr injoignable : open data seul)
        if not passes:
            raise
        return {"source": "odre", "jours": passes, "prevision": False}
    par_jour = {j["jour"]: j for j in passes} | {j["jour"]: j for j in prevus}
    return {"source": "monecowatt", "jours": [par_jour[k] for k in sorted(par_jour)], "prevision": True,
            "fichier_du": fichier.isoformat()}


# ---------------------------------------------------------------------- intensité carbone (éCO2mix)

FOSSILES = ("gaz", "fioul", "charbon")
PRODUCTIONS = ("nucleaire", "eolien", "solaire", "hydraulique", "bioenergies", "gaz", "fioul", "charbon")


def lire_eco2mix(donnees: Mapping[str, Any]) -> dict[str, Any]:
    points = []
    for r in donnees.get("results") or []:
        if r.get("taux_co2") is None:
            continue
        prod = sum(max(0.0, float(r.get(k) or 0)) for k in PRODUCTIONS)
        fossile = sum(max(0.0, float(r.get(k) or 0)) for k in FOSSILES)
        points.append({"instant": r["date_heure"], "co2": float(r["taux_co2"]),
                       "fossile_pct": round(100 * fossile / prod, 1) if prod else None})
    points.sort(key=lambda p: p["instant"])
    if not points:
        return {"points": []}
    dernier = points[-1]
    mini = min(points, key=lambda p: p["co2"])
    maxi = max(points, key=lambda p: p["co2"])
    return {"actuel": dernier["co2"], "fossile_pct": dernier["fossile_pct"], "instant": dernier["instant"],
            "min": mini, "max": maxi, "moyenne": round(sum(p["co2"] for p in points) / len(points), 1), "points": points}


async def carbone(session: aiohttp.ClientSession) -> dict[str, Any]:
    depuis = (datetime.now(UTC) - timedelta(hours=24)).strftime("%Y-%m-%dT%H:%M:%S")
    url = (URL_ODRE.format(jeu="eco2mix-national-tr") + "?order_by=date_heure%20desc&limit=100"
           f"&where=taux_co2%20is%20not%20null%20and%20date_heure%20%3E%3D%20%22{depuis}%22")
    return lire_eco2mix(await _json(session, url, headers=UA))


def niveau_carbone(g: float | None) -> str | None:
    """Échelle simplifiée d'Electricity Maps (gCO₂eq/kWh)."""
    if g is None:
        return None
    return "très faible" if g < 50 else "faible" if g < 100 else "moyen" if g < 200 else "élevé" if g < 400 else "très élevé"


# ---------------------------------------------------------------------- état des services Enedis

_BLOC = re.compile(r'<div class="status-api" data-status="(\w+)">(.*?)</div>\s*<div class="status-api__icon"', re.S)
_NOM = re.compile(r'status-api__name">(.*?)</span>', re.S)
_MSG = re.compile(r'status-api__message">(.*?)</span>', re.S)


def lire_enedis(page: str) -> list[dict[str, str]]:
    """Services de la section « Data Connect », groupe « État des API en production »."""
    debut = page.find("Data Connect")
    if debut < 0:
        return []
    prod = page.find("État des API en production", debut)
    if prod < 0:
        prod = page.find("&Eacute;tat des API en production", debut)
    if prod < 0:
        return []
    fin = page.find("<h2", prod)
    section = page[prod: fin if fin > 0 else len(page)]
    fin_groupe = section.find("<h3", 10)
    if fin_groupe > 0:
        section = section[:fin_groupe]
    out = []
    for statut, bloc in _BLOC.findall(section):
        nom, msg = _NOM.search(bloc), _MSG.search(bloc)
        out.append({"nom": html.unescape(nom.group(1).strip()) if nom else "?", "statut": statut,
                    "message": html.unescape(msg.group(1).strip()) if msg else ""})
    return out


async def enedis(session: aiohttp.ClientSession) -> dict[str, Any]:
    async with session.get(URL_ENEDIS, headers={"User-Agent": UA["User-Agent"]}, timeout=TIMEOUT) as r:
        r.raise_for_status()
        services = lire_enedis(await r.text())
    if not services:
        raise RuntimeError("page Enedis sans services lisibles (mise en page changée ?)")
    return {"services": services, "en_service": sum(s["statut"] == "up" for s in services), "total": len(services),
            "page": URL_ENEDIS}


# ---------------------------------------------------------------------- jours PP (mécanisme de capacité)

URL_PP = "https://services-rte.fr/api/public/signalsPp"
NB_PP, NB_PP_AVANT_31_12 = 22, 6


def periode_livraison(jour: date) -> tuple[date, date]:
    """Période de livraison (PL) du mécanisme de capacité qui contient le jour, ou la prochaine : 1er novembre → 31 mars."""
    a = jour.year if jour.month >= 11 else jour.year - 1
    if jour.month in (4, 5, 6, 7, 8, 9, 10):
        a = jour.year
    return date(a, 11, 1), date(a + 1, 3, 31)


def _jour_pp(s: Any) -> date | None:
    try:
        return datetime.fromisoformat(str(s)).date()
    except ValueError:
        return None


def statut_pp(jour: date, signaux: Mapping[date, bool]) -> str:
    """« pp », « non_pp », « attente » (pas encore publié) ou « hors_pl »."""
    d0, d1 = periode_livraison(jour)
    if not d0 <= jour <= d1:
        return "hors_pl"
    if jour in signaux:
        return "pp" if signaux[jour] else "non_pp"
    return "attente"


def lire_pp(leger: Mapping[str, Any], saison: Mapping[str, Any] | None, jour: date) -> dict[str, Any]:
    signaux: dict[date, bool] = {}
    for src in (saison or {}, leger):
        for e in src.get("signals") or []:
            j = _jour_pp(e.get("date"))
            if j is not None and e.get("isPp") is not None:
                signaux[j] = bool(e["isPp"])
    d0, d1 = periode_livraison(jour)
    pp = sorted(j for j, v in signaux.items() if v and d0 <= j <= d1)
    signales = (saison or {}).get("nbOfDaysReported")
    signales = len(pp) if signales is None else int(signales)
    avant_31_12 = sum(1 for j in pp if j.month in (11, 12))
    jours = [{"jour": (jour + timedelta(days=k)).isoformat(), "statut": statut_pp(jour + timedelta(days=k), signaux)} for k in range(3)]
    return {"periode": {"debut": d0.isoformat(), "fin": d1.isoformat(), "en_cours": d0 <= jour <= d1},
            "jours": jours, "signales": signales, "restants": NB_PP - signales,
            "avant_31_12": avant_31_12, "restants_avant_31_12": max(0, NB_PP_AVANT_31_12 - avant_31_12),
            "jours_pp": [j.isoformat() for j in pp], "mis_a_jour_rte": leger.get("updatedDate")}


async def pp(session: aiohttp.ClientSession, jour: date) -> dict[str, Any]:
    leger = await _json(session, URL_PP, headers=UA)
    d0, d1 = periode_livraison(jour)
    debut = datetime.combine(d0, datetime.min.time(), PARIS).astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    fin = datetime.combine(d1 + timedelta(days=1), datetime.min.time(), PARIS).astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    try:
        saison = await _json(session, URL_PP, headers=UA, params={"startDate": debut, "endDate": fin})
    except Exception:  # noqa: BLE001 (le signal du jour suffit)
        saison = None
    return lire_pp(leger, saison, jour)


# ---------------------------------------------------------------------- toutes les sources

SOURCES = {  # clé : (intervalle en minutes)
    "tempo": 60, "ejp": 30, "ecowatt": 60, "carbone": 15, "enedis": 15, "pp": 15,
}


def maintenant_paris() -> datetime:
    return datetime.now(PARIS)
