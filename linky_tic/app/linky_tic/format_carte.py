"""Attributs du capteur lu par la carte content-card-linky-new.

Noms, unités et conventions attendus par cette carte, qui les lit sans modification :
- listes `dailyweek*` : chaînes séparées par des virgules, du plus récent au plus ancien, « -1 » si absent ;
- `daily` : liste, du plus récent au plus ancien, -1 si absent ;
- puissance max en kVA (`dailyweek_MP`), heure au format « AAAA-MM-JJTHH:MM:00 » ;
- couleurs Tempo en anglais (BLUE, WHITE, RED).
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from datetime import date, timedelta
from typing import Any

from .moteur import DemiHeure, Jour
from .tarifs import COULEUR_EN, PARIS, jour_tempo

NB_DEMI_HEURES = 48


def meme_jour_an_dernier(jour: date) -> date:
    if jour.month == 2 and jour.day == 29:
        return date(jour.year - 1, 2, 28)
    return jour.replace(year=jour.year - 1)


def evolution(actuel: float, precedent: float) -> float:
    if not precedent:
        return 0.0
    return round((actuel - precedent) / precedent * 100, 1)


def _somme(jours: Mapping[date, Jour], debut: date, fin: date) -> float:
    total = 0.0
    j = debut
    while j <= fin:
        jr = jours.get(j)
        if jr is not None and jr.total is not None:
            total += jr.total
        j += timedelta(days=1)
    return round(total, 2)


def _fmt(v: float | None, n: int = 2) -> str:
    return "-1" if v is None else str(round(v, n))


def dernier_jour_complet(jours: Mapping[date, Jour], aujourd_hui: date) -> date | None:
    candidats = [j for j, jr in jours.items() if j < aujourd_hui and jr.total is not None and jr.complet]
    return max(candidats) if candidats else None


def courbes(demi_heures: Iterable[DemiHeure], dates: Iterable[date], couleurs: Mapping[date, str | None]) -> list[dict[str, Any]]:
    """Courbe par demi-heure des jours demandés, pour la carte « horloge » :
    {"date", "tempo", "kw" (48 puissances moyennes), "hc" (part HC 0/1), "eur" (coût)}, du plus ancien au plus récent."""
    voulus = set(dates)
    par_jour: dict[date, dict[int, DemiHeure]] = {}
    for dh in demi_heures:
        local = dh.debut.astimezone(PARIS)
        if local.date() not in voulus:
            continue
        rang = (local.hour * 60 + local.minute) // 30
        par_jour.setdefault(local.date(), {})[rang] = dh
    out = []
    for j in sorted(par_jour):
        slots = par_jour[j]
        kw, hc, eur = [], [], []
        for i in range(NB_DEMI_HEURES):
            dh = slots.get(i)
            if dh is None:
                kw.append(None)
                eur.append(None)
            else:
                w = dh.w_ccasn if dh.w_ccasn is not None else (dh.kwh * 2000 if dh.kwh is not None else None)
                kw.append(round(w / 1000, 3) if w is not None else None)
                eur.append(round(dh.cout, 4) if dh.cout is not None else None)
            # Part HC : tarif de l'index qui a monté pendant la demi-heure (plages réelles du compteur)
            hc.append((1 if dh.tarif == "HC" else 0) if dh is not None else (1 if (i < 12 or i >= 44) else 0))
        c = couleurs.get(j)
        out.append({"date": j.isoformat(), "tempo": COULEUR_EN.get(c) if c else None, "kw": kw, "hc": hc, "eur": eur})
    return out


def construire_attributs(
    jours: Mapping[date, Jour],
    aujourd_hui: date,
    *,
    prm: str,
    nb_jours: int = 31,
    puissance_souscrite_kva: float | None = None,
    demi_heures: Iterable[DemiHeure] = (),
    version: str = "",
) -> tuple[float, dict[str, Any]]:
    """(état, attributs) du capteur de consommation. L'état est la consommation d'hier (kWh)."""
    hier = dernier_jour_complet(jours, aujourd_hui) or aujourd_hui - timedelta(days=1)
    avant_hier = hier - timedelta(days=1)

    def total(j: date) -> float:
        jr = jours.get(j)
        return round(jr.total, 2) if jr is not None and jr.total is not None else 0.0

    jr_hier = jours.get(hier)
    hier_kwh = total(hier)
    hier_hc = round(jr_hier.hc, 2) if jr_hier and jr_hier.hc is not None else -1
    hier_hp = round(jr_hier.hp, 2) if jr_hier and jr_hier.hp is not None else -1
    cout_hier = round(jr_hier.cout, 2) if jr_hier and jr_hier.cout is not None else 0

    lundi = hier - timedelta(days=hier.weekday())
    semaine = _somme(jours, lundi, hier)
    semaine_prec = _somme(jours, lundi - timedelta(days=7), lundi - timedelta(days=1))
    memes_jours_sem_prec = _somme(jours, lundi - timedelta(days=7), hier - timedelta(days=7))

    debut_mois = hier.replace(day=1)
    mois = _somme(jours, debut_mois, hier)
    mois_al = _somme(jours, meme_jour_an_dernier(debut_mois), meme_jour_an_dernier(hier))
    fin_mois_prec = debut_mois - timedelta(days=1)
    debut_mois_prec = fin_mois_prec.replace(day=1)
    mois_prec = _somme(jours, debut_mois_prec, fin_mois_prec)
    mois_prec_al = _somme(jours, meme_jour_an_dernier(debut_mois_prec), meme_jour_an_dernier(fin_mois_prec))

    debut_annee = date(hier.year, 1, 1)
    annee = _somme(jours, debut_annee, hier)
    annee_al = _somme(jours, date(hier.year - 1, 1, 1), meme_jour_an_dernier(hier))
    annee_prec = _somme(jours, date(hier.year - 1, 1, 1), date(hier.year - 1, 12, 31))

    hc_an = sum(jr.hc or 0 for j, jr in jours.items() if j.year == hier.year and j <= hier)
    hp_an = sum(jr.hp or 0 for j, jr in jours.items() if j.year == hier.year and j <= hier)
    peak_offpeak = round(hp_an / (hc_an + hp_an) * 100, 1) if hc_an + hp_an > 0 else -1

    # Listes : construites du plus ancien au plus récent, puis inversées
    daily, dates, couts, couts_hc, couts_hp, hcs, hps, mps, mp_over, mp_time, tempo = ([] for _ in range(11))
    j = hier - timedelta(days=nb_jours - 1)
    while j <= hier:
        jr = jours.get(j)
        dates.append(f"{j.isoformat()}T00:00:00")
        if jr is None:
            jr = Jour(j)
        daily.append(round(jr.total, 2) if jr.total is not None else -1)
        hcs.append(_fmt(jr.hc))
        hps.append(_fmt(jr.hp))
        couts.append(_fmt(jr.cout))
        couts_hc.append(_fmt(jr.cout_hc))
        couts_hp.append(_fmt(jr.cout_hp))
        if jr.pmax_va is not None:
            kva = jr.pmax_va / 1000
            mps.append(str(round(kva, 2)))
            mp_over.append(str(bool(puissance_souscrite_kva) and kva > puissance_souscrite_kva).lower())
            if jr.pmax_heure is not None:
                mp_time.append(jr.pmax_heure.astimezone(PARIS).strftime("%Y-%m-%dT%H:%M:00"))
            else:
                mp_time.append("-1")
        else:
            mps.append("-1")
            mp_over.append("-1")
            mp_time.append("-1")
        tempo.append(COULEUR_EN.get(jr.couleur, "-1") if jr.couleur else "-1")
        j += timedelta(days=1)
    for lst in (daily, dates, couts, couts_hc, couts_hp, hcs, hps, mps, mp_over, mp_time, tempo):
        lst.reverse()

    couleurs_jours = {jj: jr.couleur for jj, jr in jours.items()}
    attributs: dict[str, Any] = {
        "typeCompteur": "consommation",
        "serviceEnedis": "linky-tic",
        "pdl": prm,
        "unit_of_measurement": "kWh",
        "device_class": "energy",
        "state_class": "total",
        "icon": "mdi:lightning-bolt",
        "friendly_name": f"Linky {prm} (TIC)",
        "yesterday": hier_kwh,
        "yesterdayDate": hier.isoformat(),
        "day_2": total(avant_hier),
        "yesterday_evolution": evolution(hier_kwh, total(avant_hier)),
        "yesterday_HC": hier_hc,
        "yesterday_HP": hier_hp,
        "daily_cost": cout_hier,
        "current_week": semaine,
        "last_week": semaine_prec,
        "current_week_evolution": evolution(semaine, memes_jours_sem_prec),
        "current_month": mois,
        "current_month_last_year": mois_al,
        "current_month_evolution": evolution(mois, mois_al),
        "last_month": mois_prec,
        "last_month_last_year": mois_prec_al,
        "monthly_evolution": evolution(mois_prec, mois_prec_al),
        "current_year": annee,
        "current_year_last_year": annee_al,
        "yearly_evolution": evolution(annee, annee_al),
        "last_year": annee_prec,
        "peak_offpeak_percent": peak_offpeak,
        "daily": daily,
        "dailyweek": ",".join(dates),
        "dailyweek_cost": ",".join(couts),
        "dailyweek_costHC": ",".join(couts_hc),
        "dailyweek_costHP": ",".join(couts_hp),
        "dailyweek_HC": ",".join(hcs),
        "dailyweek_HP": ",".join(hps),
        "dailyweek_MP": ",".join(mps),
        "dailyweek_MP_over": ",".join(mp_over),
        "dailyweek_MP_time": ",".join(mp_time),
        "dailyweek_Tempo": ",".join(tempo),
        "errorLastCall": "",
        "versionUpdateAvailable": False,
        "versionGit": version,
        "subscribed_power": puissance_souscrite_kva,
        "curves": courbes(demi_heures, [hier - timedelta(days=k) for k in range(7)], couleurs_jours),
    }
    return hier_kwh, attributs


def periodes_en_cours(jours: Mapping[date, Jour], aujourd_hui: date) -> dict[str, Any]:
    """Semaine, mois et année du calendrier pour l'accueil, journée en cours comprise. Les attributs de la carte, eux,
    s'arrêtent au dernier jour complet : le 1er du mois, ils montrent encore le mois d'avant.
    Évolutions : jours terminés seulement, None tant qu'il n'y en a pas."""
    auj, hier = aujourd_hui, aujourd_hui - timedelta(days=1)
    lundi, mois, an = auj - timedelta(days=auj.weekday()), auj.replace(day=1), date(auj.year, 1, 1)
    fin_prec = mois - timedelta(days=1)
    mois_prec = fin_prec.replace(day=1)
    hc = sum(jr.hc or 0 for j, jr in jours.items() if an <= j <= auj)
    hp = sum(jr.hp or 0 for j, jr in jours.items() if an <= j <= auj)
    return {
        "semaine_kwh": _somme(jours, lundi, auj),
        "semaine_derniere_kwh": _somme(jours, lundi - timedelta(days=7), lundi - timedelta(days=1)),
        "mois_kwh": _somme(jours, mois, auj),
        "mois_cout": round(sum(jr.cout or 0 for j, jr in jours.items() if mois <= j <= auj), 2),
        "mois_evolution": evolution(_somme(jours, mois, hier), _somme(jours, meme_jour_an_dernier(mois), meme_jour_an_dernier(hier)))
        if hier >= mois else None,
        "mois_dernier_kwh": _somme(jours, mois_prec, fin_prec),
        "mois_dernier_evolution": evolution(
            _somme(jours, mois_prec, fin_prec), _somme(jours, meme_jour_an_dernier(mois_prec), meme_jour_an_dernier(fin_prec))),
        "annee": auj.year,
        "annee_kwh": _somme(jours, an, auj),
        "annee_part_hp": round(hp / (hc + hp) * 100, 1) if hc + hp > 0 else None,
    }


def attributs_jour(r: Mapping[str, Any], prm: str) -> dict[str, Any]:
    """Attributs du capteur de la journée en cours (mêmes noms que l'entité MQTT « Consommation aujourd'hui »)."""
    def arrondi(cle: str, n: int) -> float | None:
        return None if r.get(cle) is None else round(r[cle], n)

    heure = r.get("pmax_heure")
    return {
        "unit_of_measurement": "kWh",
        "device_class": "energy",
        "icon": "mdi:lightning-bolt",
        "friendly_name": f"Linky {prm} (TIC) aujourd'hui",
        "jour": r["jour"].isoformat(),
        "hc_kwh": arrondi("hc_kwh", 3),
        "hp_kwh": arrondi("hp_kwh", 3),
        "cout": arrondi("cout", 2),
        "cout_hc": arrondi("cout_hc", 2),
        "cout_hp": arrondi("cout_hp", 2),
        "couleur": r.get("couleur"),
        "pmax_va": r.get("pmax_va"),
        "pmax_heure": heure.astimezone(PARIS).strftime("%Y-%m-%dT%H:%M:00") if heure else None,
    }


__all__ = ["attributs_jour", "construire_attributs", "courbes", "evolution", "jour_tempo", "periodes_en_cours"]
