"""Exports vers InfluxDB (1.8 et 2.x) et VictoriaMetrics, au format « line protocol » d'InfluxDB.

VictoriaMetrics accepte le même format sur /write : une seule mise en forme sert aux deux.
Mesures envoyées (horodatage en secondes) :
- linky_tic_jour      : un point par jour (minuit, heure de Paris) ; tags prm, couleur ; champs kWh, coûts, puissance max ;
- linky_tic_heure     : un point par heure et par (couleur, tarif) ; champs kwh, cout ;
- linky_tic_courbe    : un point par demi-heure ; tags tarif, couleur ; champs puissance_w, kwh, cout.
InfluxDB remplace un point du même horodatage : les derniers jours sont renvoyés à chaque fois. VictoriaMetrics garde
toutes les copies, ce qui fausse les sommes : il ne reçoit que les points terminés, une seule fois (`selection`).
"""

from __future__ import annotations

import base64
import json
import math
from collections.abc import Iterable, Mapping
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, time, timedelta
from typing import Any

import aiohttp

from .tarifs import PARIS

TYPES_EXPORT = ("influxdb", "victoriametrics")
DONNEES = ("jours", "heures", "courbe")
INTERVALLE_MIN = 15  # minutes
# Attente après la fin du point : dernier relevé, courbe du compteur, puissance max de la veille
ATTENTE = {"jours": timedelta(hours=1), "heures": timedelta(minutes=15), "courbe": timedelta(minutes=15)}


@dataclass
class ConfigExport:
    type: str  # influxdb ou victoriametrics
    actif: bool = False
    url: str = ""
    version: str = "1.8"  # InfluxDB : 1.8 ou 2.x
    base: str = "linky_tic"  # base InfluxDB 1.8, label db pour VictoriaMetrics
    bucket: str = ""  # InfluxDB 2.x
    organisation: str = ""  # InfluxDB 2.x
    utilisateur: str = ""
    mot_de_passe: str = ""
    jeton: str = ""  # InfluxDB 2.x
    donnees: list[str] = field(default_factory=lambda: list(DONNEES))
    intervalle: int = INTERVALLE_MIN

    @classmethod
    def depuis(cls, type_: str, d: Mapping[str, Any] | None) -> ConfigExport:
        d = dict(d or {})
        c = cls(type=type_)
        for k in ("actif", "url", "version", "base", "bucket", "organisation", "utilisateur", "mot_de_passe", "jeton"):
            if k in d and d[k] is not None:
                setattr(c, k, d[k] if k == "actif" else str(d[k]).strip())
        c.actif = bool(d.get("actif", False))
        c.donnees = [x for x in d.get("donnees", list(DONNEES)) if x in DONNEES]
        try:
            c.intervalle = max(INTERVALLE_MIN, int(d.get("intervalle") or INTERVALLE_MIN))
        except (TypeError, ValueError):
            c.intervalle = INTERVALLE_MIN
        c.url = c.url.rstrip("/")
        return c

    def public(self) -> dict[str, Any]:
        """Sans les secrets : seulement s'ils sont renseignés."""
        d = asdict(self)
        for k in ("mot_de_passe", "jeton"):
            d[k + "_defini"] = bool(d.pop(k))
        return d

    def erreurs(self) -> list[str]:
        e = []
        if not self.url.startswith(("http://", "https://")):
            e.append("URL attendue, par exemple http://192.168.1.10:8428")
        if self.type == "influxdb" and self.version == "2.x":
            if not self.bucket or not self.organisation or not self.jeton:
                e.append("InfluxDB 2.x : organisation, bucket et jeton requis")
        elif not self.base:
            e.append("Nom de base requis")
        return e


# ---------------------------------------------------------------- line protocol

def _echapper_mesure(s: str) -> str:
    return s.replace(",", r"\,").replace(" ", r"\ ")


def _echapper_tag(s: str) -> str:
    return str(s).replace("\\", "\\\\").replace(",", r"\,").replace("=", r"\=").replace(" ", r"\ ")


def ligne(mesure: str, tags: Mapping[str, Any], champs: Mapping[str, Any], instant: datetime) -> str | None:
    """Une ligne « mesure,tag=v champ=1.5 1765000000 » ; None si aucun champ numérique."""
    ch = []
    for k, v in champs.items():
        if v is None:
            continue
        if isinstance(v, bool):
            ch.append(f"{_echapper_tag(k)}={'true' if v else 'false'}")
        elif isinstance(v, (int, float)):
            if isinstance(v, float) and (math.isnan(v) or math.isinf(v)):
                continue
            ch.append(f"{_echapper_tag(k)}={float(v)!r}")
    if not ch:
        return None
    t = ",".join(f"{_echapper_tag(k)}={_echapper_tag(v)}" for k, v in sorted(tags.items()) if v not in (None, ""))
    return f"{_echapper_mesure(mesure)}{',' + t if t else ''} {','.join(ch)} {int(instant.timestamp())}"


def lignes_jours(jours: Iterable[Mapping[str, Any]], prm: str) -> list[str]:
    out = []
    for j in jours:
        if j.get("total_kwh") is None and j.get("pmax_va") is None:
            continue
        champs: dict[str, Any] = {
            "total_kwh": j.get("total_kwh"), "hc_kwh": j.get("hc_kwh"), "hp_kwh": j.get("hp_kwh"),
            "cout": j.get("cout"), "cout_hc": j.get("cout_hc"), "cout_hp": j.get("cout_hp"),
            "pmax_va": j.get("pmax_va"), "complet": bool(j.get("complet")),
        }
        for couleur, tv in (j.get("detail") or {}).items():
            for tarif, kwh in tv.items():
                champs[f"{couleur.lower()}_{tarif.lower()}_kwh"] = kwh
        instant = datetime.combine(j["jour"], time(0), PARIS)
        l = ligne("linky_tic_jour", {"prm": prm, "couleur": j.get("couleur")}, champs, instant)
        if l:
            out.append(l)
    return out


def lignes_heures(heures: Iterable[Mapping[str, Any]], prm: str) -> list[str]:
    out = []
    for h in heures:
        l = ligne("linky_tic_heure", {"prm": prm, "couleur": h["couleur"], "tarif": h["tarif"]},
                  {"kwh": h["kwh"], "cout": h.get("cout")}, h["debut"])
        if l:
            out.append(l)
    return out


def lignes_courbe(points: Iterable[Mapping[str, Any]], prm: str) -> list[str]:
    out = []
    for p in points:
        w = p.get("w_ccasn")
        if w is None and p.get("kwh") is not None:
            w = p["kwh"] * 2000
        l = ligne("linky_tic_courbe", {"prm": prm, "tarif": p.get("tarif"), "couleur": p.get("couleur")},
                  {"puissance_w": w, "kwh": p.get("kwh"), "cout": p.get("cout")}, p["debut"])
        if l:
            out.append(l)
    return out


def _fin(donnee: str, p: Mapping[str, Any]) -> datetime:
    if donnee == "jours":
        return jour_depuis(p["jour"] + timedelta(days=1))
    return p["debut"] + (timedelta(hours=1) if donnee == "heures" else timedelta(minutes=30))


def selection(donnee: str, points: Iterable[Mapping[str, Any]], apres: datetime | None, jusqua: datetime) -> list:
    """Points terminés après `apres` (déjà envoyés sinon) et au plus tard à `jusqua`."""
    return [p for p in points if (apres is None or _fin(donnee, p) > apres) and _fin(donnee, p) <= jusqua]


# ---------------------------------------------------------------- envoi

def requete_ecriture(c: ConfigExport) -> tuple[str, dict[str, str], dict[str, str]]:
    """(URL, paramètres, en-têtes) de l'écriture pour la configuration `c`."""
    entetes = {"Content-Type": "text/plain; charset=utf-8"}
    if c.type == "influxdb" and c.version == "2.x":
        entetes["Authorization"] = f"Token {c.jeton}"
        return f"{c.url}/api/v2/write", {"org": c.organisation, "bucket": c.bucket, "precision": "s"}, entetes
    if c.utilisateur:
        jeton = base64.b64encode(f"{c.utilisateur}:{c.mot_de_passe}".encode()).decode()
        entetes["Authorization"] = f"Basic {jeton}"
    return f"{c.url}/write", {"db": c.base, "precision": "s"}, entetes


async def envoyer(session: aiohttp.ClientSession, c: ConfigExport, lignes: list[str], paquet: int = 5000) -> int:
    url, params, entetes = requete_ecriture(c)
    for i in range(0, len(lignes), paquet):
        corps = "\n".join(lignes[i : i + paquet]) + "\n"
        async with session.post(url, params=params, data=corps.encode(), headers=entetes,
                                timeout=aiohttp.ClientTimeout(total=60)) as r:
            if r.status >= 300:
                raise RuntimeError(f"HTTP {r.status} : {(await r.text())[:300]}")
    return len(lignes)


async def effacer(session: aiohttp.ClientSession, c: ConfigExport, prm: str) -> None:
    """VictoriaMetrics : efface les séries Linky TIC de ce compteur, avant de renvoyer tout l'historique. Celles sans
    numéro, envoyées avant sa lecture par d'anciennes versions, partent aussi : `|` accepte un tag absent."""
    _, _, entetes = requete_ecriture(c)
    entetes.pop("Content-Type")
    noms = "|".join({"jours": "jour", "heures": "heure", "courbe": "courbe"}[d] for d in c.donnees)
    filtre = f'{{__name__=~"linky_tic_({noms})_.+",db={json.dumps(c.base)},prm=~{json.dumps('|' + prm)}}}'
    async with session.post(f"{c.url}/api/v1/admin/tsdb/delete_series", params={"match[]": filtre}, headers=entetes,
                            timeout=aiohttp.ClientTimeout(total=60)) as r:
        if r.status >= 300:
            raise RuntimeError(f"effacement refusé, HTTP {r.status} : {(await r.text())[:200]}")


async def tester(session: aiohttp.ClientSession, c: ConfigExport) -> str:
    """Envoie un point de test (mesure linky_tic_test) : vérifie à la fois l'accès et le droit d'écriture."""
    await envoyer(session, c, [ligne("linky_tic_test", {}, {"ok": 1.0}, datetime.now(PARIS))])
    return "Connexion et écriture réussies"


async def metriques(session: aiohttp.ClientSession, c: ConfigExport) -> list[str]:
    """Noms des séries Linky TIC présentes dans la base (VictoriaMetrics, InfluxDB 1.8 ; 2.x : non listé)."""
    _, _, entetes = requete_ecriture(c)
    entetes.pop("Content-Type", None)
    if c.type == "victoriametrics":
        async with session.get(f"{c.url}/api/v1/label/__name__/values", params={"match[]": f'{{db="{c.base}"}}'},
                               headers=entetes, timeout=aiohttp.ClientTimeout(total=30)) as r:
            r.raise_for_status()
            noms = (await r.json()).get("data", [])
        return sorted(n for n in noms if n.startswith("linky_tic"))
    if c.version == "2.x":
        return []
    async with session.get(f"{c.url}/query", params={"db": c.base, "q": "SHOW MEASUREMENTS"}, headers=entetes,
                           timeout=aiohttp.ClientTimeout(total=30)) as r:
        r.raise_for_status()
        d = await r.json()
    series = (d.get("results") or [{}])[0].get("series") or []
    return sorted(v[0] for s in series for v in s.get("values", []) if str(v[0]).startswith("linky_tic"))


def jour_depuis(d: date) -> datetime:
    return datetime.combine(d, time(0), PARIS)
