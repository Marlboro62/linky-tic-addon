"""Puissance souscrite : jours proches ou au-dessus, conseil (garder, baisser ou monter d'un cran), écart d'abonnement."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

PALIERS = (3, 6, 9, 12, 15, 18, 24, 30, 36)  # kVA proposés en résidentiel
SEUIL_PROCHE = 0.9  # au-delà de 90 % de la puissance souscrite : « proche »


def souscrite_kva(valeur: float | None, unite: Any = None, triphase: bool | None = None) -> float | None:
    """Puissance souscrite en kVA. Selon le mode du compteur, le ZLinky met dans le même champ des kVA (PREF) ou des
    ampères par phase (ISOUSC) : 60 A en monophasé ou 20 A en triphasé font 12 kVA.

    Conversion si l'unité est l'ampère, si la valeur n'est pas une puissance vendue, ou si elle dépasse 12 kVA sur un
    compteur déclaré monophasé ; seulement vers une puissance vendue. `triphase` : None si on ne sait pas."""
    if not valeur or valeur <= 0:
        return None
    amperes = str(unite or "").strip().lower() == "a"
    if not amperes and valeur in PALIERS and not (triphase is False and valeur > 12):
        return valeur
    for ecarte, volts in ((True, 200), (False, 600)):  # 200 VA par ampère, trois fois plus en triphasé
        kva = round(valeur * volts / 1000, 2)
        if triphase is not ecarte and kva in PALIERS and (triphase or volts == 600 or kva <= 12):
            return kva
    return valeur


def analyser(jours: Iterable[Mapping[str, Any]], kva: float | None,
             abonnements: Mapping[int, float] | None = None) -> dict[str, Any] | None:
    """jours : lignes de la table jour (pmax_va) ; abonnements : € par mois de l'offre actuelle, par kVA."""
    if not kva:
        return None
    l = [r for r in jours if r.get("pmax_va")]
    if not l:
        return None
    va = kva * 1000
    pmax = max(l, key=lambda r: r["pmax_va"])
    valeurs = sorted(r["pmax_va"] for r in l)
    p95 = valeurs[min(len(valeurs) - 1, int(round(0.95 * (len(valeurs) - 1))))]
    proches = [r for r in l if r["pmax_va"] >= SEUIL_PROCHE * va]
    dessus = [r for r in l if r["pmax_va"] > va]
    k = int(kva)
    inferieur = max((p for p in PALIERS if p < k), default=None)
    superieur = min((p for p in PALIERS if p > k), default=None)
    abos = dict(abonnements or {})

    def ecart(autre: int | None) -> float | None:
        if autre is None or k not in abos or autre not in abos:
            return None
        return round((abos[autre] - abos[k]) * 12, 2)

    # Conseil : baisser si même le maximum tient largement dans le cran inférieur ; monter si les dépassements
    # sont fréquents (le Linky coupe au-delà de la puissance souscrite, avec une tolérance) ; sinon garder.
    if inferieur and pmax["pmax_va"] < 0.8 * inferieur * 1000:
        conseil, cible = "baisser", inferieur
        texte = (f"Votre maximum ({pmax['pmax_va']:.0f} VA) tient largement dans {inferieur} kVA : "
                 f"baisser la puissance réduirait l'abonnement.")
    elif superieur and len(dessus) >= 3:
        conseil, cible = "monter", superieur
        texte = (f"{len(dessus)} jour(s) au-dessus de {k} kVA : si le compteur a coupé, {superieur} kVA "
                 f"éviterait les coupures, mais l'abonnement est plus cher.")
    else:
        conseil, cible = "garder", k
        texte = f"{k} kVA convient : {len(proches)} jour(s) au-dessus de {int(SEUIL_PROCHE * 100)} % sur la période."
    return {
        "kva": k, "jours": len(l), "max_va": pmax["pmax_va"], "max_jour": pmax["jour"], "p95_va": p95,
        "taux_max": round(pmax["pmax_va"] / va * 100, 1),
        "jours_proches": len(proches), "jours_dessus": len(dessus),
        "dessus": [{"jour": r["jour"], "pmax_va": r["pmax_va"]} for r in sorted(dessus, key=lambda r: r["jour"])][-10:],
        "inferieur": inferieur, "superieur": superieur,
        "ecart_inferieur_an": ecart(inferieur), "ecart_superieur_an": ecart(superieur),
        "conseil": conseil, "cible": cible, "texte": texte,
    }


def taux_charge(sinsts_va: float | None, kva: float | None) -> float | None:
    """Puissance apparente instantanée en % de la puissance souscrite."""
    if sinsts_va is None or not kva:
        return None
    return round(sinsts_va / (kva * 1000) * 100, 1)
