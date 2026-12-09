"""Essai sur les relevés réels du ZLinky (statistiques journalières de HA, 1/11 → 8/12/2026, lues par ha-mcp),
comparés aux données Enedis publiées par MyElectricalData pour le même compteur.

Chaque valeur est l'index à la fin du jour (dernier relevé avant minuit). L'écart toléré avec Enedis
(0,2 kWh) couvre le quart d'heure entre ce relevé et minuit.
"""

from datetime import date, datetime, time, timedelta

import pytest

from linky_tic.decoupage import nettoyer
from linky_tic.historique import releves_statistiques
from linky_tic.med_format import construire_attributs
from linky_tic.moteur import Donnees, calculer
from linky_tic.prix import Grille, LignePrix
from linky_tic.tarifs import INDEX_TEMPO_DEFAUT, PARIS


def r(v, n):
    return [v] * n


# Index à la fin de chaque jour, du 1/11/2026 au 8/12/2026 (38 jours)
FIN_DE_JOUR = {
    "easf01": [14110.183, 14112.72, 14120.932, 14128.182, 14132.553, 14141.761, 14142.488, 14145.906, 14153.173,
               14161.092, 14165.44, 14172.368, 14178.358, 14181.372, 14188.987, 14199.213, 14203.727, 14209.328,
               14214.161, 14220.716, 14228.781, 14233.515, *r(14237.14, 6), 14239.919, 14242.994, *r(14242.994, 5),
               14247.522, 14252.329, 14252.329],
    "easf02": [12079.964, 12087.105, 12092.816, 12097.921, 12104.648, 12104.648, 12111.238, 12117.764, 12123.809,
               12129.888, 12137.397, 12144.615, 12151.005, 12157.562, 12163.942, 12170.32, 12175.934, 12181.56,
               12187.557, 12194.014, 12200.217, 12206.11, *r(12206.11, 6), 12213.13, *r(12213.13, 6),
               12218.625, 12218.625, 12218.625],
    "easf03": [*r(1903.929, 5), 1906.263, 1909.804, *r(1909.804, 15), 1910.272, 1915.974, 1920.785, 1922.768,
               1923.407, 1931.523, 1939.918, 1939.918, 1942.457, 1947.945, 1953.083, 1958.07, 1962.67,
               *r(1965.059, 3)],
    "easf04": [*r(1144.423, 5), 1152.944, *r(1152.944, 16), 1159.551, 1166.118, 1171.808, 1171.808, 1177.969,
               *r(1183.116, 3), 1189.601, 1194.678, 1199.745, 1205.991, *r(1213.023, 4)],
    "easf05": [*r(446.597, 25), 449.257, *r(452.568, 3), 458.985, *r(465.352, 6), 466.048, 468.224],
    "easf06": [*r(484.244, 25), *r(489.823, 4), *r(494.984, 7), 500.558, 501.409],
}

# MyElectricalData (Enedis), du 7/12 au 7/11/2026, du plus récent au plus ancien
MED_DAILY = [11.07, 12.44, 11.66, 11.26, 10.19, 10.58, 15.3, 14.71, 18.18, 13.24, 10.18, 10.2, 10.45, 12.27, 10.7,
             10.64, 14.31, 13, 10.77, 11.3, 10.05, 16.63, 14.04, 9.59, 12.29, 14.2, 11.85, 13.92, 13.39, 9.92, 10.93]
MED_HC = [-1, -1, -1, 5.01, 5.13, 5.5, 8.82, 9.55, 11.16, 8.1, 4.01, 4.62, 4.76, 5.71, 4.09, 4.74, 8.1, 6.55, 4.78,
          5.68, 4.43, 10.25, 7.66, 3.04, 5.9, 6.99, 4.34, 7.84, 7.34, 3.39, 4.34]
MED_HP = [-1, -1, -1, 6.25, 5.07, 5.08, 6.49, 5.16, 7.02, 5.15, 6.16, 5.58, 5.69, 6.57, 6.61, 5.89, 6.2, 6.46, 6.0,
          5.63, 5.61, 6.38, 6.38, 6.56, 6.39, 7.22, 7.51, 6.08, 6.04, 6.53, 6.59]
MED_TEMPO = "RED,BLUE,WHITE,WHITE,WHITE,WHITE,WHITE,RED,BLUE,WHITE,WHITE,RED,WHITE,WHITE,WHITE,BLUE,BLUE,BLUE,BLUE,BLUE,BLUE,BLUE,BLUE,BLUE,BLUE,BLUE,BLUE,BLUE,BLUE,BLUE,BLUE".split(",")
# Prix des entités sensor.myelectricaldata_tempo_price_* de ce Home Assistant
PRIX = {("BLEU", "HC"): 0.1356, ("BLEU", "HP"): 0.1654, ("BLANC", "HC"): 0.1536, ("BLANC", "HP"): 0.1921,
        ("ROUGE", "HC"): 0.1615, ("ROUGE", "HP"): 0.7295}
MED_COUT = [None, None, None, 1.97, 1.76, 1.82, 2.65, 5.23, 2.83, 2.23, 1.83, 4.8, 1.82, 2.14, 1.83, 1.62, 2.12,
            1.96, 1.64, 1.7, 1.53, 2.44, 2.09, 1.5, 1.86, 2.14, 1.83, 2.07, 2.0, 1.54, 1.74]


def statistiques_ha(valeurs):
    """Format de recorder/statistics_during_period (période « day »), en millisecondes."""
    lignes = []
    for i, v in enumerate(valeurs):
        debut = datetime.combine(date(2026, 11, 1) + timedelta(days=i), time(0), PARIS)
        fin = debut + timedelta(days=1)
        fin = datetime.combine(fin.date(), time(0), PARIS)
        lignes.append({"start": int(debut.timestamp() * 1000), "end": int(fin.timestamp() * 1000), "state": v})
    return lignes


@pytest.fixture(scope="module")
def resultat():
    index = {c: nettoyer(releves_statistiques(statistiques_ha(v))) for c, v in FIN_DE_JOUR.items()}
    grille = Grille(LignePrix(date(2026, 1, 1), c, t, p) for (c, t), p in PRIX.items())
    return calculer(Donnees(index=index, correspondance=INDEX_TEMPO_DEFAUT, grille=grille), date(2026, 11, 2), date(2026, 12, 7))


def test_jours_comme_enedis(resultat):
    for i, attendu in enumerate(MED_DAILY):
        j = date(2026, 12, 7) - timedelta(days=i)
        jr = resultat.jours[j]
        assert jr.total == pytest.approx(attendu, abs=0.2), j
        if MED_HC[i] != -1:
            assert jr.hc == pytest.approx(MED_HC[i], abs=0.2), j
            assert jr.hp == pytest.approx(MED_HP[i], abs=0.2), j


def test_couleurs_tempo_deduites_des_index(resultat):
    nom = {"BLEU": "BLUE", "BLANC": "WHITE", "ROUGE": "RED"}
    for i, attendu in enumerate(MED_TEMPO):
        j = date(2026, 12, 7) - timedelta(days=i)
        assert nom[resultat.jours[j].couleur] == attendu, j


def test_couts_comme_myelectricaldata(resultat):
    for i, attendu in enumerate(MED_COUT):
        if attendu is None:
            continue
        j = date(2026, 12, 7) - timedelta(days=i)
        assert resultat.jours[j].cout == pytest.approx(attendu, abs=0.05), j


def test_jour_rouge_du_7_decembre(resultat):
    j = resultat.jours[date(2026, 12, 7)]
    assert j.detail == {"BLEU": {"HC": 4.807, "HP": 0.0}, "BLANC": {"HC": 0.0, "HP": 0.0}, "ROUGE": {"HC": 0.696, "HP": 5.574}}
    assert j.cout == pytest.approx(4.807 * 0.1356 + 0.696 * 0.1615 + 5.574 * 0.7295, abs=0.001)


def test_capteur_med_sur_donnees_reelles(resultat):
    etat, a = construire_attributs(resultat.jours, date(2026, 12, 8), prm="12345678901234", puissance_souscrite_kva=6)
    assert etat == pytest.approx(11.08, abs=0.01)
    assert a["dailyweek"].split(",")[0] == "2026-12-07T00:00:00"
    assert a["dailyweek_Tempo"].split(",")[:3] == ["RED", "BLUE", "WHITE"]
