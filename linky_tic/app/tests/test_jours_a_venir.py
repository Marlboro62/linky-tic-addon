"""Tempo : couleurs encore possibles, rouge annoncé par un signal PP, et la notification qui en découle."""

from datetime import UTC, date, datetime, timedelta

import pytest

from linky_tic import notifications as nt
from linky_tic import service as svc
from linky_tic import signaux as sg
from linky_tic.config import Config

from .test_service import FausseBase, FauxHA

LUNDI = date(2026, 12, 21)


def saison(rouges=(), blancs=()):
    return {**{d: "ROUGE" for d in rouges}, **{d: "BLANC" for d in blancs}}


def ouvres(debut, n):
    out, j = [], debut
    while len(out) < n:
        if sg.rouge_possible(j):
            out.append(j)
        j += timedelta(days=1)
    return out


@pytest.mark.parametrize("jour, attendu", [
    (date(2026, 12, 27), ["BLEU"]),  # dimanche
    (date(2026, 12, 26), ["BLEU", "BLANC"]),  # samedi
    (date(2026, 12, 25), ["BLEU", "BLANC"]), (date(2027, 1, 1), ["BLEU", "BLANC"]),  # jours fériés
    (date(2026, 12, 24), ["BLEU", "BLANC"]), (date(2026, 12, 31), ["BLEU", "BLANC"]),  # exclus depuis novembre 2026
    (date(2026, 12, 22), ["BLEU", "BLANC", "ROUGE"]), (date(2027, 3, 31), ["BLEU", "BLANC", "ROUGE"]),
    (date(2027, 4, 1), ["BLEU", "BLANC"]), (date(2026, 10, 30), ["BLEU", "BLANC"])])
def test_calendrier(jour, attendu):
    assert sg.couleurs_possibles(jour, {}) == attendu


def test_quotas():
    nov = ouvres(date(2026, 11, 2), 3)
    assert "ROUGE" not in sg.couleurs_possibles(date(2026, 11, 27), saison(nov))  # 3 en novembre
    assert "ROUGE" in sg.couleurs_possibles(date(2026, 12, 22), saison(nov))
    six = nov + ouvres(date(2026, 12, 1), 3)
    assert "ROUGE" not in sg.couleurs_possibles(date(2026, 12, 22), saison(six))  # 6 avant janvier
    assert "ROUGE" in sg.couleurs_possibles(date(2027, 1, 5), saison(six))
    assert "ROUGE" not in sg.couleurs_possibles(date(2027, 3, 3), saison(six + ouvres(date(2027, 1, 4), 16)))  # 22
    blancs = [date(2026, 9, 1) + timedelta(days=k) for k in range(43)]
    assert "BLANC" not in sg.couleurs_possibles(date(2027, 1, 5), saison(blancs=blancs))
    assert "BLANC" in sg.couleurs_possibles(date(2027, 9, 6), saison(blancs=blancs))  # saison suivante


def pp(**statuts):
    j = [{"jour": (LUNDI + timedelta(days=k)).isoformat(), "statut": statuts.get(f"j{k}", "attente")} for k in range(3)]
    return {"jours": j, "jours_pp": [x["jour"] for x in j if x["statut"] == "pp"]}


def test_rouge_annonce_a_j2():
    tempo = {"calendrier": {"2026-12-21": "BLEU"}}
    l = sg.jours_a_venir(tempo, pp(j0="non_pp", j1="non_pp", j2="pp"), LUNDI)
    assert len(l) == 14 and l[0]["couleur"] == "BLEU" and not l[0]["rouge_annonce"]
    assert l[1]["possibles"] == ["BLEU", "BLANC"]  # non-PP : pas de rouge
    assert l[2] == {"jour": "2026-12-23", "couleur": None, "possibles": ["ROUGE"], "rouge_annonce": True,
                    "rouge_attendu": False, "pp": "pp"}
    assert sg.rouge_annonce(l, LUNDI) == {"jour": "2026-12-23", "dans": 2}


def hiver(jour, rouges, publies=()):
    """Calendrier complet du 1er novembre à la veille de `jour`, avec ces rouges (et ceux déjà publiés ensuite)."""
    debut = date(2026, 11, 1)
    c = {debut + timedelta(days=k): "BLEU" for k in range((jour - debut).days)} | {d: "ROUGE" for d in (*rouges, *publies)}
    return {"calendrier": {d.isoformat(): x for d, x in c.items()}}


CINQ = [date(2026, 11, 26), date(2026, 11, 30), date(2026, 12, 7), date(2026, 12, 8), date(2026, 12, 22)]


def test_rouges_a_placer_fin_decembre():
    jour = date(2026, 12, 22)
    t = hiver(jour, CINQ)
    assert sg.rouges_a_placer(t, None, jour) == {"jusquau": "2026-12-31", "tires": 5, "mini": 6, "maxi": 6, "manque": 1, "nombre_jours": 4,
                                                 "jours": ["2026-12-23", "2026-12-28", "2026-12-29", "2026-12-30"]}
    assert not any(j["rouge_attendu"] for j in sg.jours_a_venir(t, None, jour))
    non = {"jours": [{"jour": "2026-12-23", "statut": "non_pp"}]}
    assert sg.rouges_a_placer(t, non, jour)["nombre_jours"] == 3


def test_rouge_attendu():
    jour = date(2026, 12, 30)  # dernier jour possible, il manque un rouge
    l = sg.jours_a_venir(hiver(jour, CINQ), None, jour)
    assert l[0]["possibles"] == ["ROUGE"] and l[0]["rouge_attendu"] and not l[0]["rouge_annonce"] and l[1]["possibles"] == ["BLEU", "BLANC"]
    # le même jour non PP : la couleur n'est plus attendue
    l = sg.jours_a_venir(hiver(jour, CINQ), {"jours": [{"jour": "2026-12-30", "statut": "non_pp"}]}, jour)
    assert l[0]["possibles"] == ["BLEU", "BLANC"] and not l[0]["rouge_attendu"]


def test_maximum_du_mois():
    jour = date(2026, 12, 23)
    annonce = {"jours": [{"jour": "2026-12-28", "statut": "pp"}], "jours_pp": ["2026-12-28"]}
    p = sg.rouges_a_placer(hiver(jour, CINQ), annonce, jour)  # le 6e est annoncé, pas encore publié
    assert p["manque"] == 0 and p["jusquau"] == "2026-12-31"
    l = {j["jour"]: j for j in sg.jours_a_venir(hiver(jour, CINQ), annonce, jour)}
    assert "ROUGE" not in l["2026-12-29"]["possibles"] and "ROUGE" in l["2027-01-04"]["possibles"]
    dix_neuf = CINQ + [date(2026, 12, 28)] + ouvres(date(2027, 1, 4), 13)
    assert "ROUGE" not in sg.couleurs_possibles(date(2027, 1, 28), saison(dix_neuf))  # 19 fin janvier
    assert "ROUGE" in sg.couleurs_possibles(date(2027, 2, 2), saison(dix_neuf))


def test_rouges_a_placer_autres_mois():
    six = [*CINQ, date(2026, 12, 28)]
    p = sg.rouges_a_placer(hiver(date(2027, 1, 4), six), None, date(2027, 1, 4))
    assert (p["jusquau"], p["manque"], p["maxi"], p["nombre_jours"], p["jours"]) == ("2027-01-31", 7, 19, 20, [])
    assert sg.rouges_a_placer(hiver(date(2026, 11, 10), []), None, date(2026, 11, 10))["jusquau"] == "2026-12-31"
    assert sg.rouges_a_placer(hiver(date(2027, 2, 10), six + ouvres(date(2027, 1, 4), 14)), None, date(2027, 2, 10))["jusquau"] == "2027-03-31"
    for jour in (date(2026, 10, 20), date(2027, 4, 2)):  # hors période
        assert sg.rouges_a_placer({"calendrier": {}}, None, jour) is None
    trop = [*six, date(2026, 12, 15)]  # calendrier contraire à la règle
    assert sg.rouges_a_placer(hiver(date(2026, 12, 29), trop), None, date(2026, 12, 29)) is None
    incomplet = hiver(date(2026, 12, 22), CINQ)
    del incomplet["calendrier"]["2026-12-01"]  # couleur passée inconnue : aucun compte
    assert sg.rouges_a_placer(incomplet, None, date(2026, 12, 22)) is None


def test_la_couleur_de_rte_l_emporte():
    tempo = {"calendrier": {"2026-12-21": "BLEU", "2026-12-22": "BLANC"}}
    l = sg.jours_a_venir(tempo, pp(j1="pp"), LUNDI)
    assert l[1]["possibles"] == ["BLANC"] and sg.rouge_annonce(l, LUNDI) is None
    assert sg.rouge_annonce(sg.jours_a_venir({"calendrier": {}}, pp(j0="pp"), LUNDI), LUNDI) is None  # aujourd'hui


def test_attente_ne_veut_pas_dire_bleu():
    l = sg.jours_a_venir({"calendrier": {}}, pp(), LUNDI)
    assert l[2]["possibles"] == ["BLEU", "BLANC", "ROUGE"]


def service(monkeypatch, option="TEMPO", tempo=True):
    monkeypatch.setattr(svc, "aujourd_hui", lambda: LUNDI)
    s = svc.Service(Config(option_tarifaire=option), FausseBase(), FauxHA())
    s.signaux = {"pp": {"donnees": pp(j2="pp")}} | ({"tempo": {"donnees": {"calendrier": {"2026-12-21": "BLEU"}}}} if tempo else {})
    return s


def test_service(monkeypatch):
    assert service(monkeypatch).resume_instantane()["rouge_annonce"] == {"jour": "2026-12-23", "dans": 2}
    for s in (service(monkeypatch, "BASE"), service(monkeypatch, tempo=False)):  # hors Tempo, ou calendrier illisible
        assert s.jours_a_venir() == [] and s.resume_instantane()["rouge_annonce"] is None


@pytest.mark.parametrize("annonce, titres", [
    ({"jour": "2026-12-23", "dans": 2}, ["🔴 Jour ROUGE annoncé mercredi 23 décembre"]), ({"jour": "2026-12-22", "dans": 1}, []), (None, [])])
def test_notification(annonce, titres):
    c = {"instantane": {"rouge_annonce": annonce}}
    l = nt.evaluer(nt.ConfigNotif(), c, LUNDI, datetime(2026, 12, 21, 12, tzinfo=UTC))
    assert [a.titre for a in l] == titres
    assert nt.evaluer(nt.ConfigNotif.depuis({"alertes": {"rouge_j2": False}}), c, LUNDI, datetime(2026, 12, 21, 12, tzinfo=UTC)) == []
