"""Production injectée sur le réseau (index EAIT) et revenu du contrat de rachat (EDF OA).

L'énergie d'un jour est la différence de l'index d'injection entre minuit et minuit (heure de Paris). Le revenu
applique à chaque jour le tarif de rachat en vigueur ce jour-là : le tarif d'un contrat OA est révisé chaque année
à la date anniversaire du contrat (indexation), d'où une liste de tarifs datés, saisis par l'utilisateur.
Les années de contrat vont d'une date anniversaire à la suivante, comme les factures de rachat.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Any



@dataclass
class ContratRachat:
    mise_en_service: date | None = None  # début du contrat : date anniversaire des années de contrat
    tarifs: list[tuple[date, float]] = field(default_factory=list)  # (à partir du, €/kWh)

    @classmethod
    def depuis(cls, d: dict | None) -> "ContratRachat":
        d = d or {}
        mes = date.fromisoformat(d["mise_en_service"]) if d.get("mise_en_service") else None
        tarifs = sorted((date.fromisoformat(t["debut"]), float(t["prix"])) for t in d.get("tarifs") or [] if t.get("debut"))
        return cls(mes, tarifs)

    def en_dict(self) -> dict:
        return {"mise_en_service": self.mise_en_service.isoformat() if self.mise_en_service else None,
                "tarifs": [{"debut": d.isoformat(), "prix": p} for d, p in self.tarifs]}

    def prix(self, jour: date) -> float | None:
        p = None
        for debut, prix in self.tarifs:
            if debut <= jour:
                p = prix
        return p

    def annee(self, jour: date) -> tuple[date, date] | None:
        """Année de contrat qui contient `jour` : [anniversaire, anniversaire suivant)."""
        if not self.mise_en_service:
            return None
        m = self.mise_en_service

        def anniv(a: int) -> date:
            try:
                return date(a, m.month, m.day)
            except ValueError:  # 29 février
                return date(a, 2, 28)

        debut = anniv(jour.year) if anniv(jour.year) <= jour else anniv(jour.year - 1)
        return debut, anniv(debut.year + 1)


def valider_contrat(d: dict) -> ContratRachat:
    """Saisie de l'interface → contrat ; ValueError si une date ou un prix est illisible."""
    try:
        mes = date.fromisoformat(str(d["mise_en_service"])) if d.get("mise_en_service") else None
        tarifs = []
        for t in d.get("tarifs") or []:
            if not str(t.get("debut") or "").strip() and not str(t.get("prix") or "").strip():
                continue
            prix = float(str(t["prix"]).replace(",", "."))
            if not 0 <= prix <= 2:
                raise ValueError("Tarif de rachat hors limites (0 à 2 €/kWh)")
            tarifs.append((date.fromisoformat(str(t["debut"])), prix))
    except (KeyError, TypeError) as e:
        raise ValueError("Date ou tarif illisible") from e
    return ContratRachat(mes, sorted(tarifs))


def energie_depuis_maxima(maxima: list[tuple[date, float]]) -> dict[date, float]:
    """kWh injectés par jour d'après la plus haute valeur de l'index chaque jour (`Base.maxima_journaliers`) :
    écart avec le jour précédent qui a des relevés. Après un trou, toute l'énergie du trou tombe sur le jour
    qui le termine (le total reste juste) ; le tout premier jour, sans référence, n'est pas compté."""
    out: dict[date, float] = {}
    precedent = None
    for jour, v in sorted(maxima):
        if precedent is not None and v >= precedent:
            out[jour] = round(v - precedent, 4)
        precedent = v if precedent is None else max(precedent, v)
    return out


def bilan(jours: dict[date, float], contrat: ContratRachat, aujourdhui: date) -> dict[str, Any]:
    """Jours, mois et années de contrat avec le revenu ; résumé (aujourd'hui, hier, mois, année de contrat)."""
    def euros(j: date, kwh: float) -> float | None:
        p = contrat.prix(j)
        return None if p is None else kwh * p

    def somme(liste: list[date]) -> dict:
        kwh = sum(jours[j] for j in liste)
        e = [euros(j, jours[j]) for j in liste]
        connus = [x for x in e if x is not None]
        return {"kwh": round(kwh, 3), "euros": round(sum(connus), 2) if connus else None, "jours": len(liste),
                "complet_prix": len(connus) == len(e)}

    tous = sorted(jours)
    out: dict[str, Any] = {
        "jours": [{"jour": j, "kwh": jours[j], "euros": None if euros(j, jours[j]) is None else round(euros(j, jours[j]), 3)}
                  for j in tous if j > aujourdhui - timedelta(days=60)],
        "mois": [], "annees": [],
    }
    parmois: dict[str, list[date]] = {}
    for j in tous:
        parmois.setdefault(f"{j.year}-{j.month:02d}", []).append(j)
    out["mois"] = [{"mois": m, **somme(l)} for m, l in sorted(parmois.items())]
    if contrat.mise_en_service and tous:
        a = contrat.annee(max(tous[0], contrat.mise_en_service))
        while a and a[0] <= aujourdhui:
            liste = [j for j in tous if a[0] <= j < a[1]]
            out["annees"].append({"debut": a[0], "fin": a[1] - timedelta(days=1), "prix": contrat.prix(a[0]), **somme(liste)})
            a = contrat.annee(a[1])
    hier = aujourdhui - timedelta(days=1)
    annee = contrat.annee(aujourdhui)
    debut_annee = annee[0] if annee else date(aujourdhui.year, 1, 1)
    out["resume"] = {
        "aujourdhui": somme([j for j in tous if j == aujourdhui]),
        "hier": somme([j for j in tous if j == hier]),
        "mois": somme([j for j in tous if (j.year, j.month) == (aujourdhui.year, aujourdhui.month)]),
        "annee": {**somme([j for j in tous if j >= debut_annee]), "debut": debut_annee, "contrat": bool(annee)},
        "prix_actuel": contrat.prix(aujourdhui),
    }
    return out
