"""Export CSV pour le comparateur de JC144 (format « conso-courbe-30min »)."""

from datetime import UTC, date, datetime, timedelta

import pytest

from linky_tic.decoupage import DEMI_HEURE, bornes_jour
from linky_tic.jc144 import construire, jours_complets


def points(jour: date, w=lambda i: 1000.0, sauf=(), cle="w_ccasn"):
    d0, d1 = bornes_jour(jour)
    out, t, i = [], d0, 0
    while t < d1:
        if i not in sauf:
            out.append({"debut": t, cle: w(i)})
        t += DEMI_HEURE
        i += 1
    return out


def energie_lue_par_le_simulateur(texte: str) -> dict[str, float]:
    """Réplique du calcul du simulateur : lignes 3 et suivantes, minuit = fin de la veille,
    pas = nombre de points du jour // 24, énergie du créneau (Wh) = valeur / pas."""
    jours: dict[str, list[int]] = {}
    for l in texte.splitlines()[2:]:
        horodate, w = l.split(";")
        jour, heure = horodate.split("T")
        if heure.startswith("00:00"):
            jour = (date.fromisoformat(jour) - timedelta(days=1)).isoformat()
        jours.setdefault(jour, []).append(int(w))
    return {j: sum(v) / (len(v) // 24) / 1000 for j, v in jours.items()}


def test_jour_normal_et_entete():
    nom, texte, n = construire(points(date(2026, 12, 7), lambda i: 400 + i), "12345678901234")
    lignes = texte.splitlines()
    assert nom == "conso-courbe-30min_12345678901234_20261207-20261207.csv" and n == 1
    assert lignes[0] == "Courbe de charge Linky (pas 30 min) - PRM 12345678901234"
    assert lignes[1] == "Horodate fin de pas;Puissance moyenne (W)"
    assert lignes[2] == "2026-12-07T00:30:00;400" and lignes[-1] == "2026-12-08T00:00:00;447"
    assert len(lignes) == 2 + 48
    assert energie_lue_par_le_simulateur(texte)["2026-12-07"] == pytest.approx(sum(400 + i for i in range(48)) / 2 / 1000)


def test_index_si_pas_de_ccasn_et_jour_incomplet_ecarte():
    p = points(date(2026, 12, 6), lambda i: 0.25, cle="kwh") + points(date(2026, 12, 7), sauf={10})
    j = jours_complets(p)
    assert list(j) == [date(2026, 12, 6)]
    assert j[date(2026, 12, 6)][0] == ("2026-12-06T00:30:00", 500)  # 0,25 kWh en 30 min = 500 W
    assert construire(points(date(2026, 12, 7), sauf={0}), "1") is None


def test_passage_heure_d_ete_46_demi_heures():
    p = points(date(2027, 3, 28))
    assert len(p) == 46
    lignes = jours_complets(p)[date(2027, 3, 28)]
    assert len(lignes) == 48
    # fins de demi-heure qui n'existent pas (02:00 CET devient 03:00 CEST)
    assert ("2027-03-28T02:00:00", 0) in lignes and ("2027-03-28T02:30:00", 0) in lignes
    nom, texte, _ = construire(p, "1")
    assert energie_lue_par_le_simulateur(texte)["2027-03-28"] == pytest.approx(23.0)  # 23 h à 1 kW


def test_passage_heure_d_hiver_50_demi_heures():
    p = points(date(2026, 10, 25))
    assert len(p) == 50
    lignes = dict(jours_complets(p)[date(2026, 10, 25)])
    assert len(lignes) == 48
    # 02:00 et 02:30 existent deux fois (heure d'été puis d'hiver) : demi-heures réunies
    assert lignes["2026-10-25T02:00:00"] == 2000 and lignes["2026-10-25T02:30:00"] == 2000
    assert lignes["2026-10-25T03:00:00"] == 1000
    nom, texte, _ = construire(p, "1")
    assert energie_lue_par_le_simulateur(texte)["2026-10-25"] == pytest.approx(25.0)  # 25 h à 1 kW


def test_plusieurs_jours_chronologiques():
    p = points(date(2026, 12, 7)) + points(date(2026, 12, 5)) + points(date(2026, 12, 6))
    nom, texte, n = construire(p, "9")
    assert n == 3 and nom.endswith("_20261205-20261207.csv")
    horodates = [l.split(";")[0] for l in texte.splitlines()[2:]]
    assert horodates == sorted(horodates) and len(horodates) == 144
