"""Le jour Tempo change à 6 h : l'alerte de la veille ne doit pas revenir après minuit pour le mauvais jour."""

from datetime import date, datetime

import pytest

from linky_tic import notifications as nt
from linky_tic.tarifs import PARIS

CFG = nt.ConfigNotif.depuis({"alertes": {"blanc_demain": True}})


def alertes(couleur, *instant):
    m = datetime(*instant, tzinfo=PARIS)
    return nt.evaluer(CFG, {"instantane": {"couleur_demain": couleur}}, m.date(), m)


@pytest.mark.parametrize("couleur, cle", [("ROUGE", "rouge"), ("BLANC", "blanc")])
def test_pas_de_seconde_alerte_apres_minuit(couleur, cle):
    soir, nuit = alertes(couleur, 2026, 12, 21, 20, 5), alertes(couleur, 2026, 12, 22, 0, 3)
    assert [a.cle for a in soir] == [a.cle for a in nuit] == [f"{cle}:{date(2026, 12, 22)}"]  # même clé : envoyée une fois
    assert soir[0].titre.endswith("demain") and soir[0].message.startswith("Mardi 22 décembre")


def test_decouverte_la_nuit():
    """Linky TIC démarré à 3 h : l'alerte part, avec le bon jour."""
    a = alertes("ROUGE", 2026, 12, 22, 3, 0)[0]
    assert a.titre == "🔴 Jour Tempo ROUGE aujourd'hui à partir de 6 h" and a.message.startswith("Mardi 22 décembre")


def test_apres_6_h_c_est_le_jour_suivant():
    assert alertes("ROUGE", 2026, 12, 22, 10, 45)[0].cle == f"rouge:{date(2026, 12, 23)}"
