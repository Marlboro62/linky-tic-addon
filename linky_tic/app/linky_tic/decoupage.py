"""Découpage des relevés d'index en heures, demi-heures et jours, par couleur Tempo et par tarif.

Principe : un index EASF ne monte que pendant son tarif (HC ou HP) et sa couleur. La consommation d'un
créneau est la différence de l'index entre le début et la fin du créneau. La valeur de l'index à une
borne est interpolée entre le relevé d'avant et celui d'après (le ZLinky publie environ tous les
quart d'heure) : la consommation de 23 h 55 reste sur la bonne journée.

Toutes les dates-heures sont « aware » ; les jours sont ceux de Paris (minuit à minuit), comme les
données quotidiennes d'Enedis.
"""

from __future__ import annotations

import math
from bisect import bisect_right
from collections import defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, time, timedelta

from .tarifs import COULEURS, PARIS, jour_tempo

Releve = tuple[datetime, float]

HEURE = timedelta(hours=1)
DEMI_HEURE = timedelta(minutes=30)
# Au-delà de cet écart entre deux relevés, on n'interpole plus (add-on arrêté, ZLinky muet…) :
# la consommation de la période sans relevé tombe sur le créneau du relevé suivant.
ECART_INTERPOLATION_MAX = timedelta(hours=2)


def nettoyer(releves: Iterable[Releve]) -> list[Releve]:
    """Trie les relevés, retire les valeurs vides, nulles et les baisses (index qui ne peut que monter).

    Une baisse vient d'une valeur parasite (0 au redémarrage du ZLinky, état restauré…) : on la saute.
    """
    tries = sorted(
        ((t, float(v)) for t, v in releves if v is not None and not math.isnan(float(v)) and float(v) > 0),
        key=lambda r: r[0],
    )
    out: list[Releve] = []
    for t, v in tries:
        if out and v < out[-1][1] - 1e-6:
            continue
        if out and t == out[-1][0]:
            out[-1] = (t, max(v, out[-1][1]))
            continue
        out.append((t, v))
    return out


def valeur_a(releves: list[Releve], instant: datetime, temps: list[datetime] | None = None) -> float | None:
    """Valeur de l'index à un instant ; None avant le premier relevé et après le dernier.

    `releves` doit sortir de `nettoyer`. `temps` (les seuls instants) évite de les reconstruire.
    """
    if not releves:
        return None
    ts = temps if temps is not None else [r[0] for r in releves]
    i = bisect_right(ts, instant)
    if i == 0:
        return None
    t0, v0 = releves[i - 1]
    if t0 == instant:
        return v0
    if i == len(releves):
        return None  # après le dernier relevé : la valeur peut encore monter
    t1, v1 = releves[i]
    if t1 - t0 <= ECART_INTERPOLATION_MAX:
        return v0 + (v1 - v0) * ((instant - t0) / (t1 - t0))
    return v0


def tronquer(instant: datetime, pas: timedelta) -> datetime:
    """Début du créneau (heure ou demi-heure) qui contient l'instant, en UTC."""
    u = instant.astimezone(UTC)
    secondes = int(pas.total_seconds())
    epoch = int(u.timestamp())
    return datetime.fromtimestamp(epoch - epoch % secondes, UTC)


def deltas(releves: list[Releve], debut: datetime, fin: datetime, pas: timedelta = HEURE) -> dict[datetime, float]:
    """Consommation (kWh) de chaque créneau [t, t + pas) entre debut et fin, en UTC.

    Un créneau dont une borne est inconnue (avant le premier relevé, après le dernier) est absent.
    """
    out: dict[datetime, float] = {}
    if not releves:
        return out
    ts = [r[0] for r in releves]
    t = tronquer(max(debut, releves[0][0]), pas)
    fin = min(fin, releves[-1][0])
    a = valeur_a(releves, t, ts)
    while t + pas <= fin:
        b = valeur_a(releves, t + pas, ts)
        if a is not None and b is not None:
            out[t] = round(max(0.0, b - a), 6)
        a = b
        t += pas
    return out


def prolonger(index: Mapping[str, list[Releve]]) -> dict[str, list[Releve]]:
    """Index qui n'ont pas bougé, prolongés jusqu'au dernier relevé reçu. Home Assistant ne signale que les changements :
    les index rouges restent muets des semaines, et sans cela aucune journée ne serait complète avant le prochain rouge."""
    fin = max((l[-1][0] for l in index.values() if l), default=None)
    return {c: [*l, (fin, l[-1][1])] if l and l[-1][0] < fin else l for c, l in index.items()}


def heure_en_cours(releves: list[Releve], fin: datetime) -> tuple[datetime, float] | None:
    """(début de l'heure, kWh déjà consommés) pour l'heure entamée au dernier relevé ; None si elle est entière."""
    if not releves or releves[-1][0] >= fin:
        return None
    h = tronquer(releves[-1][0], HEURE)
    avant = valeur_a(releves, h, [r[0] for r in releves])
    return None if avant is None or releves[-1][0] == h else (h, round(max(0.0, releves[-1][1] - avant), 6))


def bornes_jour(jour: date) -> tuple[datetime, datetime]:
    """Minuit à minuit, heure de Paris (23 ou 25 heures aux changements d'heure)."""
    debut = datetime.combine(jour, time(0), PARIS)
    fin = datetime.combine(jour + timedelta(days=1), time(0), PARIS)
    return debut.astimezone(UTC), fin.astimezone(UTC)


def jour_local(instant: datetime) -> date:
    return instant.astimezone(PARIS).date()


@dataclass
class JourIndex:
    """Consommation d'un jour, par index (kWh)."""

    date: date
    par_index: dict[str, float] = field(default_factory=dict)
    heures: int = 0  # heures pour lesquelles tous les index sont connus
    heures_attendues: int = 24

    @property
    def complet(self) -> bool:
        return self.heures >= self.heures_attendues


def agreger_jours(horaires: Mapping[str, Mapping[datetime, float]]) -> dict[date, JourIndex]:
    """Somme des consommations horaires par jour de Paris et par index."""
    cles = list(horaires)
    jours: dict[date, JourIndex] = {}
    heures_vues: dict[date, dict[datetime, int]] = defaultdict(lambda: defaultdict(int))
    for cle, serie in horaires.items():
        for h, kwh in serie.items():
            j = jour_local(h)
            ji = jours.get(j)
            if ji is None:
                d0, d1 = bornes_jour(j)
                ji = jours[j] = JourIndex(j, heures_attendues=round((d1 - d0) / HEURE))
            ji.par_index[cle] = ji.par_index.get(cle, 0.0) + kwh
            heures_vues[j][h] += 1
    for j, ji in jours.items():
        ji.heures = sum(1 for n in heures_vues[j].values() if n == len(cles))
        ji.par_index = {k: round(v, 6) for k, v in ji.par_index.items()}
    return jours


def couleur_depuis_conso(
    horaires: Mapping[str, Mapping[datetime, float]],
    correspondance: Mapping[str, tuple[str, str]],
    jour: date,
) -> str | None:
    """Couleur Tempo d'un jour, déduite de l'index qui a monté (pour l'historique sans STGE).

    Heures pleines de 6 h à 22 h ce jour-là, sinon heures creuses de 22 h à 6 h le lendemain.
    """
    hp = dict.fromkeys(COULEURS, 0.0)
    hc = dict.fromkeys(COULEURS, 0.0)
    for cle, serie in horaires.items():
        if cle not in correspondance:
            continue
        couleur, tarif = correspondance[cle]
        for h, kwh in serie.items():
            if kwh <= 0 or jour_tempo(h) != jour:
                continue
            (hp if tarif == "HP" else hc)[couleur] += kwh
    for compte in (hp, hc):
        meilleur = max(compte, key=compte.get)
        if compte[meilleur] > 0:
            return meilleur
    return None


def pmax_du_jour(
    smaxsn: list[Releve],
    jour: date,
    smaxsn_veille: list[Releve] | None = None,
    marge_minuit: timedelta = timedelta(minutes=2),
) -> tuple[float, datetime | None] | None:
    """Puissance apparente maximale d'un jour (VA) et heure où le ZLinky l'a publiée.

    SMAXSN fait foi : le ZLinky le publie à chaque hausse, et il repart de zéro à minuit. Les relevés des
    toutes premières minutes peuvent encore porter le maximum de la veille : ils sont ignorés.

    SMAXSN-1 ne sert qu'en secours, pour un jour sans relevé SMAXSN : le ZLinky ne le republie pas chaque
    jour (valeur figée plusieurs jours de suite, simple restauration après « unavailable »). Il n'est
    retenu que s'il change le lendemain, par rapport à sa valeur précédente.
    """
    d0, d1 = bornes_jour(jour)
    du_jour = sorted((t, v) for t, v in smaxsn if d0 + marge_minuit <= t < d1 and v and v > 0)  # 0 : pas encore reçue
    if du_jour:
        haut = max(v for _, v in du_jour)
        heure = min(t for t, v in du_jour if v == haut)
        return float(haut), heure
    if not smaxsn_veille:
        return None
    l0, l1 = bornes_jour(jour + timedelta(days=1))
    precedent = None
    for t, v in sorted(smaxsn_veille):
        if v is None or v <= 0:
            continue
        if l0 + marge_minuit <= t < l1 and precedent is not None and v != precedent:
            return float(v), None
        if t >= l1:
            break
        precedent = v
    return None


def points_ccasn(releves: Iterable[Releve]) -> dict[datetime, float]:
    """Courbe de charge du Linky : chaque valeur CCASN publiée à l'instant T est la puissance moyenne (W)
    de la demi-heure qui se termine à T (T arrondi à la demi-heure la plus proche). Un 0 n'efface pas une vraie valeur :
    le ZLinky en publie un quand il redémarre."""
    out: dict[datetime, float] = {}
    for t, w in releves:
        if w is None or w < 0:
            continue
        fin = tronquer(t + DEMI_HEURE / 2, DEMI_HEURE)
        if w > 0 or fin - DEMI_HEURE not in out:
            out[fin - DEMI_HEURE] = float(w)
    return out
