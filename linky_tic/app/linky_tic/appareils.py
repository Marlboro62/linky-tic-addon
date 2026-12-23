"""Consommation par appareil : les compteurs d'énergie suivis par Home Assistant, croisés avec Tempo et les prix.

Les appareils sont ceux du tableau de bord Énergie de Home Assistant (« Appareils individuels »). Leurs statistiques
donnent la consommation de chaque heure ; chaque heure reçoit ensuite la couleur Tempo et le tarif du moment, puis son
coût dans trois offres : Tempo, Heures creuses et Base (hors abonnement).
- L'offre du compteur est chiffrée avec les prix appliqués (page « Mon offre »), les deux autres avec le tarif Bleu
  d'EDF du catalogue, en vigueur ce jour-là.
- Une plage d'heures creuses peut commencer à la demie : l'heure est alors partagée en deux moitiés égales.
- Après une coupure, Home Assistant peut recompter tout le total d'une prise en une heure. Une heure où un appareil
  consomme plus que la maison entière est donc écartée, et signalée.
- Un compteur peut rester à 0 alors que l'appareil consomme (petite puissance, module qui ne compte pas) : ses kWh sont
  alors estimés d'après sa puissance moyenne de chaque heure, et signalés comme tels.

Le compteur de la page part d'une date choisie et se remet à zéro à la demande, à une date prévue ou tous les ans. Rien
n'est effacé dans Home Assistant : seul le point de départ change, et le bilan de la période finie est archivé.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from typing import Any

from . import comparatif as cmp
from .decoupage import DEMI_HEURE, bornes_jour, jour_local
from .prix import Grille
from .tarifs import PARIS, est_heure_creuse_tempo, jour_tempo

OFFRES = ("TEMPO", "HC_HP", "BASE")
OFFRE_COMPTEUR = {"TEMPO": "TEMPO", "HC": "HC_HP", "BASE": "BASE"}
DEUX_TARIFS = ("TEMPO", "HC_HP")  # offres détaillées en heures creuses et heures pleines
JOURS_MAX = 366
RECUL_MAX = 3 * 366  # jours : départ le plus ancien du compteur
PERIODES_MAX = 24
# Deux compteurs côte à côte : celui du contrat (à régler) et celui de l'année civile (toujours là) ; clés en base
COMPTEURS = {"contrat": "appareils_compteur", "annee": "appareils_annee"}
HEURE = timedelta(hours=1)
IMMOBILE_KWH = 0.005  # en dessous, le compteur n'a pas bougé (la plupart comptent par pas de 0,01 kWh)


def nom_court(nom: str) -> str:
    """« Cumulus Energy » → « Cumulus »."""
    return re.sub(r"[\s_-]+(energy|énergie|energie|consommation)$", "", nom.strip(), flags=re.IGNORECASE) or nom


def compteur_immobile(heures: Iterable[tuple[datetime, float]]) -> bool:
    return sum(kwh for _, kwh in heures if kwh > 0) < IMMOBILE_KWH


def energie(puissances: Iterable[tuple[datetime, float]]) -> list[tuple[datetime, float]]:
    """Watts moyens d'une heure → kWh de cette heure."""
    return [(heure, w / 1000) for heure, w in puissances if w > 0]


@dataclass
class Contexte:
    option: str  # celle du compteur : TEMPO, HC ou BASE
    couleurs: Mapping[date, str]
    plages: list[tuple[time, time]]
    grille: Grille
    catalogue: Mapping[str, Any]
    puissance: int = 6
    maison: Mapping[datetime, float] = field(default_factory=dict)  # kWh de la maison, par heure complète
    _bleu: dict[date, dict[str, dict]] = field(default_factory=dict)
    _moities: dict[datetime, list] = field(default_factory=dict)

    @property
    def offre(self) -> str:
        return OFFRE_COMPTEUR[self.option]

    def tarif_bleu(self, jour: date) -> dict[str, dict]:
        """Type d'offre → variante du tarif Bleu d'EDF en vigueur ce jour-là."""
        if jour not in self._bleu:
            out: dict[str, dict] = {}
            for fournisseur, o in cmp.offres_en_vigueur(self.catalogue, jour):
                if fournisseur != "EDF" or o["offer_type"] not in OFFRES or o["offer_name"] not in ("Tarif Bleu", "Tempo"):
                    continue
                v = o["power_variants"]
                out[o["offer_type"]] = next((x for x in v if int(x.get("power_kva", 0)) == self.puissance), v[0])
            self._bleu[jour] = out
        return self._bleu[jour]

    def plausible(self, heure: datetime, kwh: float) -> bool:
        """Un appareil ne consomme pas plus que la maison (marge : horloges et arrondis des prises)."""
        maison = self.maison.get(heure)
        if not maison:  # inconnue ou à zéro (trou dans les relevés du Linky) : on s'en tient à la puissance souscrite
            return kwh <= self.puissance * 1.2
        # Un relevé du Linky en retard range la consommation dans l'heure d'à côté : la plus forte des trois compte
        voisines = [self.maison.get(heure + k * HEURE) or 0.0 for k in (-1, 1)]
        return kwh <= max(maison, *voisines) * 1.15 + 0.15


def _moities(ctx: Contexte, heure: datetime) -> list[tuple[str | None, str, dict[str, float | None], dict[str, str]]]:
    """(couleur, tarif du compteur, prix du kWh par offre, HC ou HP par offre) des deux demi-heures ; calculé une fois pour tous les appareils."""
    if heure in ctx._moities:
        return ctx._moities[heure]
    out = ctx._moities[heure] = []
    for debut in (heure, heure + DEMI_HEURE):
        local = debut.astimezone(PARIS)
        jt = jour_tempo(debut)
        couleur = ctx.couleurs.get(jt)
        creuse = cmp.dans_plages(local.time(), ctx.plages)
        cle = cmp.Cle(hc=creuse, hc_tempo=est_heure_creuse_tempo(debut), week_end=local.weekday() >= 5,
                      hiver=local.month in cmp.MOIS_HIVER, couleur=couleur, pointe_ejp=False)
        if ctx.option == "TEMPO":
            c, tarif, jour_prix = couleur, "HC" if cle.hc_tempo else "HP", jt
        else:  # hors Tempo, une seule « couleur » interne : la colonne Bleu
            c, tarif, jour_prix = "BLEU", "HC" if ctx.option == "HC" and creuse else "HP", local.date()
        out.append((c, tarif, {
            offre: ctx.grille.prix(jour_prix, c, tarif) if offre == ctx.offre
            else cmp.prix(offre, ctx.tarif_bleu(jt if offre == "TEMPO" else local.date()).get(offre, {}), cle)
            for offre in OFFRES}, {"TEMPO": "HC" if cle.hc_tempo else "HP", "HC_HP": "HC" if creuse else "HP"}))
    return out


def _vide() -> dict[str, Any]:
    return {"total_kwh": 0.0, "hc_kwh": 0.0, "hp_kwh": 0.0, "detail": {}, "couts": dict.fromkeys(OFFRES, 0.0), "ecarte_kwh": 0.0,
            "par_tarif": {o: {t: {"kwh": 0.0, "cout": 0.0} for t in ("HC", "HP")} for o in DEUX_TARIFS}}


def _ajouter(cumul: dict[str, Any], ctx: Contexte, heure: datetime, kwh: float) -> None:
    if not ctx.plausible(heure, kwh):
        cumul["ecarte_kwh"] += kwh
        return
    part = kwh / 2
    for couleur, tarif, prix, tarifs in _moities(ctx, heure):
        cumul["total_kwh"] += part
        cumul["hc_kwh" if tarif == "HC" else "hp_kwh"] += part
        if couleur:
            d = cumul["detail"].setdefault(couleur, {})
            d[tarif] = d.get(tarif, 0.0) + part
        couts = {o: None if p is None else part * float(p) for o, p in prix.items()}
        _additionner(cumul["couts"], couts)
        for offre, t in tarifs.items():
            d = cumul["par_tarif"][offre][t]
            d["kwh"] += part
            _additionner(d, {"cout": couts[offre]})


def _additionner(couts: dict[str, float | None], autres: Mapping[str, float | None]) -> None:
    """Un prix inconnu rend le coût inconnu : un total partiel tromperait la comparaison."""
    for offre, v in autres.items():
        couts[offre] = None if v is None or couts[offre] is None else couts[offre] + v


def _arrondir(c: dict[str, Any], ctx: Contexte) -> dict[str, Any]:
    r = lambda v, n: None if v is None else round(v, n)  # noqa: E731
    couts = {o: r(v, 4) for o, v in c["couts"].items()}
    return {"total_kwh": r(c["total_kwh"], 3), "hc_kwh": r(c["hc_kwh"], 3), "hp_kwh": r(c["hp_kwh"], 3),
            "detail": {k: {t: r(v, 3) for t, v in d.items()} for k, d in c["detail"].items()},
            "couts": couts, "cout": couts[ctx.offre], "ecarte_kwh": r(c["ecarte_kwh"], 1)}


def par_jour(ctx: Contexte, heures: Iterable[tuple[datetime, float]], debut: date, fin: date, aujourd_hui: date) -> dict[str, Any]:
    """Total de la période, et une ligne par jour (minuit à minuit, comme la page « Jours »)."""
    total, jours = _vide(), {debut + timedelta(days=i): _vide() for i in range((fin - debut).days + 1)}
    for heure, kwh in heures:
        j = jour_local(heure)
        if kwh > 0 and j in jours:
            _ajouter(jours[j], ctx, heure, kwh)
    for c in jours.values():
        for k in ("total_kwh", "hc_kwh", "hp_kwh", "ecarte_kwh"):
            total[k] += c[k]
        for couleur, d in c["detail"].items():
            for tarif, v in d.items():
                t = total["detail"].setdefault(couleur, {})
                t[tarif] = t.get(tarif, 0.0) + v
        _additionner(total["couts"], c["couts"])
        for offre, tarifs in c["par_tarif"].items():
            for tarif, v in tarifs.items():
                d = total["par_tarif"][offre][tarif]
                d["kwh"] += v["kwh"]
                _additionner(d, {"cout": v["cout"]})
    par_tarif = {o: {t: {"kwh": round(v["kwh"], 3), "cout": None if v["cout"] is None else round(v["cout"], 4)} for t, v in d.items()}
                 for o, d in total["par_tarif"].items()}
    return {**_arrondir(total, ctx), "par_tarif": par_tarif, "jours": [
        {"jour": j, "couleur": ctx.couleurs.get(j), "complet": j < aujourd_hui, **_arrondir(c, ctx)} for j, c in jours.items()]}


def par_heure(ctx: Contexte, heures: Iterable[tuple[datetime, float]]) -> list[dict[str, Any]]:
    out = []
    for heure, kwh in sorted(heures):
        c = _vide()
        _ajouter(c, ctx, heure, max(0.0, kwh))
        out.append({"debut": heure, **_arrondir(c, ctx)})
    return out


# ---------------------------------------------------------------------- compteur remis à zéro

def lire_annuel(texte: Any) -> str | None:
    """« 13/10 » → « 13/10 » ; vide : pas de remise à zéro annuelle."""
    texte = str(texte or "").strip()
    if not texte:
        return None
    m = re.fullmatch(r"(\d{1,2})/(\d{1,2})", texte)
    try:
        if not m:
            raise ValueError
        jour, mois = int(m[1]), int(m[2])
        date(2024, mois, jour)  # année bissextile : le 29/02 est admis
    except ValueError:
        raise ValueError("Date annuelle attendue sous la forme jour/mois, par exemple 13/10") from None
    return f"{jour}/{mois}"


def _anniversaire(annee: int, annuel: str) -> date:
    jour, mois = (int(x) for x in annuel.split("/"))
    try:
        return date(annee, mois, jour)
    except ValueError:  # 29/02 d'une année ordinaire
        return date(annee, 2, 28)


def prochaine_remise(depuis: datetime, annuel: str | None, prevue: date | None) -> datetime | None:
    """Première remise à zéro automatique après `depuis` : la date prévue ou l'anniversaire, à minuit (heure de Paris)."""
    annee = jour_local(depuis).year
    jours = [_anniversaire(annee + k, annuel) for k in (0, 1)] if annuel else []
    if prevue:
        jours.append(prevue)
    return min((d for d in (bornes_jour(j)[0] for j in jours) if d > depuis), default=None)


def resume(resultat: Mapping[str, Any], debut: datetime, fin: datetime, auto: bool) -> dict[str, Any]:
    """Bilan d'une période, gardé en base : les appareils qui ont consommé, sans le détail des jours."""
    champs = ("id", "nom", "compris_dans", "estime", "total_kwh", "hc_kwh", "hp_kwh", "couts", "par_tarif", "ecarte_kwh")
    return {"debut": debut.isoformat(), "fin": fin.isoformat(), "auto": auto, "offre": resultat["offre"],
            "appareils": [{k: a[k] for k in champs} for a in resultat["appareils"] if a["total_kwh"] > 0]}
