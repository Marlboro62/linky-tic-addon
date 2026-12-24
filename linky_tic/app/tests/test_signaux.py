"""Signaux publics : lecture des réponses de RTE (Tempo, EcoWatt, éCO2mix), EDF (EJP) et Enedis (DataHub)."""

from datetime import date

import pytest

from linky_tic import comparatif as cmp
from linky_tic import signaux as sg

from .test_comparatif import demi_heures


def test_bilan_tempo():
    c = {date(2026, 9, 1) + __import__("datetime").timedelta(days=k): "BLEU" for k in range(84)}
    c.update({date(2026, 12, 1): "ROUGE", date(2026, 12, 2): "BLANC", date(2026, 12, 9): "BLANC"})
    b = sg.bilan_tempo(c, date(2026, 12, 9))
    assert b["saison"] == "2026-2027" and b["aujourdhui"] == "BLANC" and b["demain"] is None
    assert b["utilises"] == {"BLEU": 84, "BLANC": 2, "ROUGE": 1}
    assert b["restants"] == {"ROUGE": 21, "BLANC": 41, "BLEU": 365 - 22 - 43 - 84}


def test_ejp_edf():
    cal = {"content": {"options": [{"option": "EJP", "calendrier": [
        {"dateApplication": "2026-12-07", "statut": "EJP"}, {"dateApplication": "2026-12-08", "statut": "EJP"},
        {"dateApplication": "2026-12-09", "statut": "NON_EJP"}, {"dateApplication": "2026-12-10", "statut": "NON_DEFINI"}]}]}}
    saison = {"content": [{"libelle": "EJP 2026 2027", "nombreJours": 22, "nombreJoursTires": 9, "premierJour": "2026-11-01",
                           "dernierJour": "2027-03-31", "etat": "OUVERTE"}]}
    e = sg.lire_ejp(cal, saison, date(2026, 12, 9))
    assert e["aujourdhui"] is False and e["demain"] is None
    assert e["saison"]["restants"] == 13 and e["jours_ejp"] == ["2026-12-07", "2026-12-08"]
    assert sg.jours_ejp(e) == {date(2026, 12, 7), date(2026, 12, 8)}
    assert sg.jours_ejp(None) is None


def test_comparatif_avec_jours_ejp_reels():
    # 8 décembre 2026 (jour EJP réel, BLEU en Tempo) : pointe de 7 h à 1 h ; le 9 à 0 h 30 compte encore pour le 8
    lignes = demi_heures(date(2026, 12, 8), "BLEU", {3: 2000, 10: 2000}) + demi_heures(date(2026, 12, 9), "BLEU", {0: 2000})
    v = {"ejp_normal": .2, "ejp_peak": .8}
    reel = cmp.ventiler(lignes, cmp.lire_plages("22:00-06:00"), {date(2026, 12, 8)})
    assert reel.ejp_reel and cmp.chiffrer("EJP", v, reel)[0] == __import__("pytest").approx(2 * .2 + 2 * .8 + 2 * .8)
    approche = cmp.ventiler(lignes, cmp.lire_plages("22:00-06:00"))  # sans calendrier : jours rouges (aucun ici)
    assert cmp.chiffrer("EJP", v, approche)[0] == __import__("pytest").approx(6 * .2)


def test_ecowatt_odre_et_rte():
    odre = {"results": [{"date": "2026-12-08", "couleur_du_jour": 1, **{f"h{h}": 1 for h in range(24)}, "h18": 2,
                         "message": "Pas dâ€™alerte."}]}
    j = sg.lire_ecowatt_odre(odre)[0]
    assert j["jour"] == "2026-12-08" and j["niveau"] == 1 and j["heures"][18] == 2 and j["message"] == "Pas d’alerte."
    rte = {"signals": [{"jour": "2026-12-10T00:00:00+01:00", "dvalue": 2, "message": "Tendu",
                        "values": [{"pas": h, "hvalue": 0 if h < 6 else 2} for h in range(24)]}]}
    j = sg.lire_ecowatt_rte(rte)[0]
    assert j["jour"] == "2026-12-10" and j["heures"][0] == 0 and j["heures"][19] == 2


def test_ecowatt_monecowatt():
    texte = "261208|0F0X11X12H3K2X11X1|Production décarbonée|Pas d’alerte.|Tendu|Très tendu|"
    j = sg.lire_monecowatt(texte, date(2026, 12, 8))
    assert [d["jour"] for d in j] == ["2026-12-08", "2026-12-09", "2026-12-10", "2026-12-11"]
    assert [d["niveau"] for d in j] == [0, 1, 2, 1] and all(d["publie"] for d in j)
    assert j[0]["heures"][:6] == [0] * 6 and j[0]["heures"][6:] == [1] * 18 and j[0]["message"] == "Production décarbonée"
    assert j[2]["heures"] == [3] * 8 + [2] * 3 + [1] * 13 and j[2]["message"] == "Tendu"
    # Fichier de la veille : décalé d'un jour, le dernier jour est « pas d'alerte » par défaut
    j = sg.lire_monecowatt(texte, date(2026, 12, 9))
    assert [d["niveau"] for d in j] == [1, 2, 1, 1] and [d["publie"] for d in j] == [True, True, True, False]
    # Fichier ancien (plus de 3 jours) : pas d'alerte partout, comme sur le site
    j = sg.lire_monecowatt("261123|0F0X11X11X11X1|a|b||", date(2026, 12, 9))
    assert [d["niveau"] for d in j] == [1] * 4 and not any(d["publie"] for d in j) and j[0]["jour"] == "2026-12-09"
    with pytest.raises(ValueError):
        sg.lire_monecowatt("261208|n'importe quoi|", date(2026, 12, 8))


def test_texte_des_jours_feries():
    assert sg.texte_fete(date(2026, 12, 23)) is None
    assert sg.texte_fete(date(2026, 12, 24)) == "🎄 Veille de Noël : demain est férié."
    assert sg.texte_fete(date(2026, 12, 25)) == "🎄 Joyeux Noël ! Aujourd'hui est férié."
    # La veille du jour de l'An regarde l'année suivante ; les fêtes mobiles suivent Pâques
    assert sg.texte_fete(date(2026, 12, 31)) == "🎉 Veille du jour de l'An : demain est férié."
    assert sg.texte_fete(date(2027, 1, 1)) == "🎉 Bonne année 2027 ! Aujourd'hui est férié."
    assert sg.texte_fete(date(2027, 3, 29)) == "🐣 Lundi de Pâques : aujourd'hui est férié."
    assert sg.texte_fete(date(2027, 5, 5)) == "🕊️ Veille de l'Ascension : demain est férié."
    # Ascension le 7 mai 2043, veille du 8 mai : les deux phrases
    assert sg.texte_fete(date(2043, 5, 7)) == ("🕊️ Jeudi de l'Ascension : aujourd'hui est férié. "
                                               "🇫🇷 Veille du 8 mai, victoire de 1945 : demain est férié.")
    # Deux fêtes le même jour (Ascension le 1er mai 2008) : un seul jour férié
    assert len(sg.jours_feries(2027)) == 11 and len(sg.jours_feries(2008)) == 10


def test_fin_de_saison_tempo():
    assert sg.paques(2027) == date(2027, 3, 28) and sg.paques(2026) == date(2026, 4, 5)
    f = sg.jours_feries(2027)
    assert {date(2027, 3, 29), date(2027, 5, 6), date(2027, 5, 17), date(2027, 1, 1), date(2027, 12, 25)} <= f
    # Demain (10/12) connu : décompte à partir du 11/12 ; rouges du lundi au vendredi hors fériés jusqu'au 31/03
    b = sg.fin_de_saison({"ROUGE": 18, "BLANC": 31}, date(2026, 12, 10), date(2027, 8, 31))
    r = b["rouges"]
    # 11/12/2026 → 31/03/2027 : 79 jours du lundi au vendredi, moins le 24, 25 et 31/12, le 01/01 et le 29/03
    assert (r["jours_possibles"], r["part"], r["par_semaine"]) == (74, 0.243, 1.2)
    assert b["blancs"]["jours_possibles"] == 226 and b["a_partir_du"] == date(2026, 12, 11)
    # Hors période rouge (été) : aucun jour possible, part inconnue
    ete = sg.fin_de_saison({"ROUGE": 0, "BLANC": 2}, date(2027, 6, 1), date(2027, 8, 31))
    assert ete["rouges"]["jours_possibles"] == 0 and ete["rouges"]["part"] is None
    # Le bilan Tempo l'inclut, à partir du dernier jour dont la couleur est connue
    t = sg.bilan_tempo({date(2026, 12, 9): "BLANC", date(2026, 12, 10): "BLEU"}, date(2026, 12, 9))
    assert t["fin_de_saison"]["a_partir_du"] == date(2026, 12, 11)


def test_eco2mix():
    d = {"results": [
        {"date_heure": "2026-12-09T01:30:00+00:00", "taux_co2": 44, "nucleaire": 50208, "eolien": 4477, "hydraulique": 3812,
         "bioenergies": 983, "solaire": 0, "gaz": 5515, "fioul": 45, "charbon": 0},
        {"date_heure": "2026-12-08T15:45:00+00:00", "taux_co2": 70, "nucleaire": 50000, "gaz": 7000, "fioul": 100}]}
    c = sg.lire_eco2mix(d)
    assert c["actuel"] == 44 and c["max"]["co2"] == 70 and c["moyenne"] == 57
    assert c["fossile_pct"] == round(100 * 5560 / (50208 + 4477 + 3812 + 983 + 5515 + 45), 1)
    assert sg.niveau_carbone(44) == "très faible" and sg.niveau_carbone(90) == "faible" and sg.niveau_carbone(None) is None


PAGE_ENEDIS = """<h2>Data Connect</h2><h3>État des API bac à sable</h3>
<div class="status-api" data-status="down"><div class="status-api__text"><span class="status-api__name">Mesures</span>
<span class="status-api__message">Indisponible</span></div>
<div class="status-api__icon"></div></div>
<h3>État des API en production</h3>
<div class="status-api" data-status="up"><div class="status-api__text"><span class="status-api__name">Authorize</span>
<span class="status-api__message">En service</span><em class="status-api__status">En Service</em></div>
<div class="status-api__icon"><img src=""/></div></div>
<div class="status-api" data-status="down"><div class="status-api__text"><span class="status-api__name">Donn&eacute;es g&eacute;n&eacute;rales V1</span>
<span class="status-api__message">Indisponible temporairement</span></div>
<div class="status-api__icon"><img src=""/></div></div>
<h2>Autoconsommation collective</h2><h3>État des API en production</h3>
<div class="status-api" data-status="up"><div class="status-api__text"><span class="status-api__name">Autre</span></div>
<div class="status-api__icon"></div></div>"""


def test_enedis_production_data_connect_seulement():
    s = sg.lire_enedis(PAGE_ENEDIS)
    assert [(x["nom"], x["statut"]) for x in s] == [("Authorize", "up"), ("Données générales V1", "down")]
    assert s[1]["message"] == "Indisponible temporairement"


def test_jours_pp():
    leger = {"updatedDate": "2026-12-08T19:00:03", "signals": [{"date": "2026-12-09T00:00:00+01:00", "isPp": False}]}
    saison = {"nbOfDaysReported": 4, "signals": [
        {"date": f"2026-{m}T00:00:00+01:00", "isPp": True} for m in ("11-26", "11-30", "12-07", "12-08")] + [
        {"date": "2026-12-06T00:00:00+01:00", "isPp": False}]}
    p = sg.lire_pp(leger, saison, date(2026, 12, 9))
    assert [d["statut"] for d in p["jours"]] == ["non_pp", "attente", "attente"]
    assert p["signales"] == 4 and p["restants"] == 18 and p["avant_31_12"] == 4 and p["restants_avant_31_12"] == 2
    assert p["jours_pp"] == ["2026-11-26", "2026-11-30", "2026-12-07", "2026-12-08"] and p["periode"]["en_cours"]
    # hors période de livraison : la prochaine (novembre)
    p = sg.lire_pp({"signals": []}, None, date(2027, 6, 15))
    assert p["periode"] == {"debut": "2027-11-01", "fin": "2028-03-31", "en_cours": False}
    assert [d["statut"] for d in p["jours"]] == ["hors_pl"] * 3 and p["signales"] == 0
    assert sg.periode_livraison(date(2027, 2, 10)) == (date(2026, 11, 1), date(2027, 3, 31))
