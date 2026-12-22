"""Étiquette énergie estimée : barème officiel, partage de l'électricité, saisie du logement et cas sans réponse."""

from datetime import date, timedelta

import pytest

from linky_tic import logement as lg

AUJ = date(2026, 12, 22)


def jours(fin=AUJ, n=400, ete=8.0, hiver=20.0, sauf=lambda j: False):
    r = []
    for i in range(n):
        j = fin - timedelta(days=i)
        if not sauf(j):
            r.append({"jour": j, "total_kwh": hiver if j.month in (11, 12, 1, 2, 3) else ete})
    return r


def maison(**k):
    return lg.valider({"surface": "100", "personnes": 2, "chauffage": "electrique", "eau": "cumulus", **k})


@pytest.mark.parametrize("surface,montagne,energie,climat", [
    (120, False, [70, 110, 180, 250, 330, 420], [6, 11, 30, 50, 70, 100]), (40, False, [70, 110, 180, 250, 330, 420], [6, 11, 30, 50, 70, 100]),
    (20, False, [88, 128, 230, 300, 385, 476], [8, 13, 34, 54, 74, 104]), (5, False, [146, 186, 386, 505, 622, 739], [11, 16, 44, 68, 90, 122]),
    (9.5, False, [129, 169, 342, 446, 553.5, 662.5], [10.5, 15.5, 41, 63.5, 85.5, 116.5]),
    (120, True, [70, 110, 180, 250, 390, 500], [6, 11, 30, 50, 80, 110]), (20, True, [88, 128, 230, 300, 445, 556], [8, 13, 34, 54, 84, 114]),
])
def test_seuils_officiels(surface, montagne, energie, climat):
    assert lg.seuils(surface, montagne) == (energie, climat)


def test_bareme_complet_et_croissant():
    assert list(lg.SEUILS) == list(range(8, 41))
    for a in range(8, 41):
        v = lg.SEUILS[a]
        assert len(v) == 12 and list(v[:6]) == sorted(v[:6]) and list(v[6:]) == sorted(v[6:])
        assert a == 8 or all(x <= y for x, y in zip(v, lg.SEUILS[a - 1], strict=True))


def test_rang_arrondi_inferieur():
    s, _ = lg.seuils(100)
    assert [lg.rang(x, s) for x in (0, 69.99, 70, 109.9, 110, 249.9, 250, 419.9, 420, 9999)] == [0, 0, 1, 1, 2, 3, 4, 5, 6, 6]


def test_coefficient_selon_la_date():
    assert [lg.coefficient(date(*d)) for d in ((2025, 12, 31), (2026, 1, 1), (2026, 12, 31), (2027, 1, 1))] == [2.3, 1.9, 1.9, 1.7]


def test_tout_electrique():
    r = lg.bilan(maison(), jours(), AUJ)
    n = sum(1 for i in range(1, 366) if (AUJ - timedelta(days=i)).month in (11, 12, 1, 2, 3))
    assert r["statut"] == "ok" and r["electricite"] == 365 * 8 + n * 12
    u = r["usages"]
    assert u["chauffage"] == n * 12 and u["eau"] == 1600 and u["eclairage"] == u["auxiliaires"] == 200
    assert sum(u.values()) == r["electricite"]
    assert r["etiquette"]["energie_m2"] == int((n * 12 + 2000) * 1.9 / 100) and r["etiquette"]["classe"] == "B"
    assert r["tout_compris"]["energie_m2"] > r["etiquette"]["energie_m2"]
    assert r["prochain"]["coefficient"] == 1.7 and "prochain" not in lg.bilan(maison(), jours(date(2027, 2, 1)), date(2027, 2, 1))


def test_co2_peut_degrader_la_note():
    """Au gaz : la moins bonne des deux notes ; les kWh de la facture (PCS) sont convertis en PCI."""
    r = lg.bilan(maison(chauffage="gaz", eau="gaz", quantites={"gaz": "15 000"}), jours(hiver=8.0), AUJ)
    e = r["etiquette"]
    assert r["combustibles"][0]["kwh"] == 13514 and r["usages"]["chauffage"] == r["usages"]["eau"] == 0
    assert (e["classe_energie"], e["classe_climat"], e["classe"]) == ("C", "D", "D")


def test_bois_et_appoint_electrique():
    r = lg.bilan(maison(chauffage="buches", appoint="electrique", quantites={"buches": "5"}), jours(), AUJ)
    seul = lg.bilan(maison(), jours(), AUJ)
    assert r["etiquette"]["energie_m2"] - seul["etiquette"]["energie_m2"] in (79, 80, 81)
    assert r["etiquette"]["classe_climat"] == "A" and r["annees"] == [] or r["annees"][0]["classe"] is None


def test_eau_chaude_mesuree():
    """La consommation mesurée remplace l'estimation ; sans elle (y compris logement déjà enregistré), rien ne change."""
    l = maison(eau_kwh="450,5")
    assert l["eau_kwh"] == 450.5 and lg.bilan(l, jours(), AUJ)["usages"]["eau"] == 450
    assert lg.bilan(maison(eau_kwh="0"), jours(), AUJ)["usages"]["eau"] == 0
    ancien = {k: v for k, v in maison().items() if k != "eau_kwh"}
    assert lg.bilan(ancien, jours(), AUJ)["usages"] == lg.bilan(maison(eau_kwh=""), jours(), AUJ)["usages"]
    assert lg.bilan(ancien, jours(), AUJ)["usages"]["eau"] == 1600
    u = lg.bilan(maison(eau_kwh=20000), jours(), AUJ)  # jamais plus que l'électricité mesurée
    assert sum(u["usages"].values()) == pytest.approx(u["electricite"], abs=3)
    gaz = lg.bilan(maison(eau="gaz", eau_kwh=450, quantites={"gaz": 1000}), jours(), AUJ)
    assert gaz["usages"]["eau"] == 0  # champ masqué : ignoré
    with pytest.raises(ValueError, match="eau chaude"):
        maison(eau_kwh="abc")


def test_poele_a_petrole():
    """Radiateurs électriques éteints : rien n'est compté en chauffage électrique, le pétrole pèse surtout sur le CO2."""
    r = lg.bilan(maison(chauffage="petrole", quantites={"petrole": "300"}), jours(hiver=8.7), AUJ)
    assert r["usages"]["chauffage"] == 0 and r["combustibles"][0]["kwh"] == 2880
    assert r["etiquette"]["co2_m2"] == int((2880 * 0.324 + 1600 * 0.065 + 200 * 0.069 + 200 * 0.064) / 100)


def test_quantite_manquante_pas_de_lettre():
    r = lg.bilan(maison(appoint="granules"), jours(), AUJ)
    assert r["statut"] == "quantites" and r["etiquette"] is None and r["manque"] == ["Granulés de bois"]


def test_reseau_de_chaleur_sans_co2():
    r = lg.bilan(maison(chauffage="reseau", quantites={"reseau": 9000}), jours(), AUJ)
    assert r["etiquette"]["classe_climat"] is None and r["etiquette"]["classe"] == r["etiquette"]["classe_energie"]
    assert lg.bilan(maison(chauffage="reseau", co2_reseau=300, quantites={"reseau": 9000}), jours(), AUJ)["etiquette"]["co2_m2"] > 26


def test_historique_insuffisant():
    assert lg.bilan(None, jours(), AUJ)["statut"] == "a_saisir"
    assert lg.bilan(maison(), jours(n=200), AUJ)["statut"] == "historique"
    assert lg.bilan(maison(), [], AUJ)["statut"] == "historique"
    assert lg.bilan(maison(), jours(sauf=lambda j: j.month == 1), AUJ)["statut"] == "historique"  # un hiver sans janvier
    trous = lg.bilan(maison(), jours(sauf=lambda j: j.day in (5, 6)), AUJ)  # quelques jours perdus : estimés
    assert trous["statut"] == "ok" and trous["electricite"] == lg.bilan(maison(), jours(), AUJ)["electricite"]


def test_vehicule_et_climatisation():
    l = maison(a_retirer=1000, climatisation=True)
    ete = [{**j, "total_kwh": j["total_kwh"] + (6 if j["jour"].month in (7, 8) else 0)} for j in jours()]
    u = lg.bilan(l, ete, AUJ)["usages"]
    assert u["froid"] == 62 * 6 and u["autres"] >= 1000
    assert lg.bilan(maison(a_retirer=90000), jours(), AUJ)["usages"]["eau"] == 0  # plus que mesuré : jamais négatif


def test_annees_comparables():
    r = lg.bilan(maison(), jours(n=1100), AUJ)
    assert [a["annee"] for a in r["annees"]] == [2025, 2024] and all(a["classe"] == "B" for a in r["annees"])


@pytest.mark.parametrize("champs", [{"surface": ""}, {"surface": "abc"}, {"surface": "nan"}, {"surface": 2}, {"chauffage": ""}, {"chauffage": "x"},
                                    {"eau": "pac"}, {"appoint": "x"}, {"personnes": 0}, {"a_retirer": -1}, {"quantites": {"gaz": "-3"}}])
def test_saisie_refusee(champs):
    with pytest.raises(ValueError):
        maison(**{"chauffage": "gaz", **champs})


def test_saisie_francaise_et_inconnus():
    l = maison(surface="92,5", appoint="electrique", quantites={"buches": "3,5", "autre": 4, "gaz": ""}, inconnu=1)
    assert l["surface"] == 92.5 and l["appoint"] == "" and l["quantites"] == {"buches": 3.5} and "inconnu" not in l


def test_api(tmp_path):
    from .test_acces import essai

    async def scenario(c):
        assert (await (await c.get("/api/logement")).json())["statut"] == "a_saisir"
        assert (await c.post("/api/logement", json={"surface": 5})).status == 400
        assert (await c.post("/api/logement", json=[1])).status == 400
        r = await c.post("/api/logement", json={"surface": 80, "chauffage": "pac", "eau": "thermodynamique"})
        assert r.status == 200 and (await r.json())["statut"] == "historique"
        assert (await (await c.get("/api/logement")).json())["logement"]["surface"] == 80

    essai(tmp_path, scenario)

