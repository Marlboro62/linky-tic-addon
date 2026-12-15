from datetime import date

import pytest

from linky_tic.decoupage import nettoyer
from linky_tic.moteur import Donnees, calculer
from linky_tic.prix import Grille, LignePrix
from linky_tic.tarifs import COULEURS, INDEX_TEMPO_DEFAUT

from .outils import paris, simuler

PRIX_2026 = {("BLEU", "HC"): 0.1325, ("BLEU", "HP"): 0.1612, ("BLANC", "HC"): 0.1499, ("BLANC", "HP"): 0.1871,
             ("ROUGE", "HC"): 0.1575, ("ROUGE", "HP"): 0.7060}


def grille(debut=date(2026, 1, 1), prix=PRIX_2026, majoration=0.0, a_partir=None):
    lignes = [LignePrix(debut, c, t, p) for (c, t), p in prix.items()]
    if a_partir:
        lignes += [LignePrix(a_partir, c, t, round(p + majoration, 4)) for (c, t), p in prix.items()]
    return Grille(lignes)


COULEURS_TEST = {date(2026, 12, 5): "BLANC", date(2026, 12, 6): "BLEU", date(2026, 12, 7): "ROUGE",
                 date(2026, 12, 8): "ROUGE", date(2026, 12, 9): "BLANC"}


def donnees(g=None, couleurs=None):
    idx = simuler(paris(2026, 12, 5, 23), paris(2026, 12, 9, 7), COULEURS_TEST.__getitem__)
    return Donnees(
        index={c: nettoyer(r) for c, r in idx.items()},
        correspondance=INDEX_TEMPO_DEFAUT,
        grille=g or grille(),
        couleurs=couleurs or {},
    )


def test_jour_rouge_hc_hp_et_cout():
    r = calculer(donnees(), date(2026, 12, 7), date(2026, 12, 8))
    j = r.jours[date(2026, 12, 7)]
    # 1 kW constant : 24 kWh, HC de 0 h à 6 h (6 h, veille bleue) et de 22 h à 24 h (2 h, rouge)
    assert j.complet
    assert j.total == pytest.approx(24.0, abs=0.01)
    assert j.hc == pytest.approx(8.0, abs=0.01)
    assert j.hp == pytest.approx(16.0, abs=0.01)
    assert j.detail["BLEU"]["HC"] == pytest.approx(6.0, abs=0.01)
    assert j.detail["ROUGE"]["HC"] == pytest.approx(2.0, abs=0.01)
    assert j.detail["ROUGE"]["HP"] == pytest.approx(16.0, abs=0.01)
    attendu = 6 * 0.1325 + 2 * 0.1575 + 16 * 0.7060
    assert j.cout == pytest.approx(attendu, abs=0.01)
    assert j.cout_hc == pytest.approx(6 * 0.1325 + 2 * 0.1575, abs=0.01)
    assert j.couleur == "ROUGE"
    assert j.source_couleur == "index"


def test_couleur_observee_prioritaire():
    r = calculer(donnees(couleurs={date(2026, 12, 7): ("ROUGE", "stge")}), date(2026, 12, 7), date(2026, 12, 7))
    assert r.jours[date(2026, 12, 7)].source_couleur == "stge"


def test_grille_datee_change_de_prix_en_cours_de_periode():
    g = grille(majoration=0.1, a_partir=date(2026, 12, 8))
    r = calculer(donnees(g), date(2026, 12, 7), date(2026, 12, 8))
    j7, j8 = r.jours[date(2026, 12, 7)], r.jours[date(2026, 12, 8)]
    assert j8.cout - j7.cout == pytest.approx(24 * 0.1 + (6 * 0.1575 - 6 * 0.1325), abs=0.02)


def test_prix_manquant_donne_un_cout_inconnu():
    g = Grille([LignePrix(date(2026, 1, 1), "BLEU", t, 0.15) for t in ("HC", "HP")])
    r = calculer(donnees(g), date(2026, 12, 7), date(2026, 12, 7))
    assert r.jours[date(2026, 12, 7)].cout is None
    assert r.jours[date(2026, 12, 7)].total == pytest.approx(24.0, abs=0.01)


def test_grille_avant_premiere_date():
    g = grille(debut=date(2027, 1, 1))
    assert g.prix(date(2026, 12, 31), "BLEU", "HC") is None
    assert g.prix(date(2027, 1, 1), "BLEU", "HC") == 0.1325
    assert set(g.actuelle(date(2027, 2, 1))) == set(COULEURS)


def test_demi_heures_et_heures():
    r = calculer(donnees(), date(2026, 12, 7), date(2026, 12, 7))
    assert len(r.demi_heures) == 48
    assert all(dh.kwh == pytest.approx(0.5, abs=0.01) for dh in r.demi_heures)
    assert r.demi_heures[0].tarif == "HC" and r.demi_heures[0].couleur == "BLEU"  # 0 h : jour Tempo de la veille
    assert r.demi_heures[12].tarif == "HP" and r.demi_heures[12].couleur == "ROUGE"
    assert r.demi_heures[12].cout == pytest.approx(0.5 * 0.7060, abs=0.001)
    assert len(r.horaires) == 24
    assert sum(sum(h.kwh.values()) for h in r.horaires) == pytest.approx(24.0, abs=0.01)


def test_plages_hc_du_compteur_et_non_horaires_fixes():
    """Plages saisonnières (réforme des heures creuses) : HC de 2 h à 6 h et de 13 h à 17 h. Le tarif de chaque
    demi-heure suit l'index qui a monté, pas les horaires Tempo 22 h - 6 h."""
    from linky_tic.format_carte import courbes
    from linky_tic.tarifs import PARIS

    def hc_ete(t):
        h = t.astimezone(PARIS).hour
        return 2 <= h < 6 or 13 <= h < 17

    idx = simuler(paris(2026, 12, 6, 23), paris(2026, 12, 8, 2), COULEURS_TEST.__getitem__, est_hc=hc_ete)
    d = Donnees(index={c: nettoyer(r) for c, r in idx.items()}, correspondance=INDEX_TEMPO_DEFAUT, grille=grille())
    r = calculer(d, date(2026, 12, 7), date(2026, 12, 7))
    tarifs = {dh.debut.astimezone(PARIS).strftime("%H:%M"): dh.tarif for dh in r.demi_heures}
    assert tarifs["14:00"] == "HC" and tarifs["14:30"] == "HC"  # après-midi en HC
    assert tarifs["23:00"] == "HP" and tarifs["00:30"] == "HP"  # hors plages du compteur, malgré les horaires Tempo
    assert tarifs["03:00"] == "HC" and tarifs["18:00"] == "HP"
    assert r.jours[date(2026, 12, 7)].hc == pytest.approx(8.0, abs=0.05)  # 2-6 h et 13-17 h : 8 h à 1 kW
    c = courbes(r.demi_heures, [date(2026, 12, 7)], {date(2026, 12, 7): "ROUGE"})[0]
    assert c["hc"][28] == 1 and c["hc"][46] == 0 and c["hc"][6] == 1
