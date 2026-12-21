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
    assert l[2] == {"jour": "2026-12-23", "couleur": None, "possibles": ["ROUGE"], "rouge_annonce": True, "pp": "pp"}
    assert sg.rouge_annonce(l, LUNDI) == {"jour": "2026-12-23", "dans": 2}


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
