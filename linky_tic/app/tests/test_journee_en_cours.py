"""Capteur de la journée en cours (sensor.tic_linky_<PRM>_today), lu par la carte sans MQTT."""

import asyncio
from datetime import UTC, date, datetime

import pytest

from linky_tic import service as svc
from linky_tic.config import Config

from .test_service import FausseBase, FauxHA

AUJ = date(2026, 12, 8)
JOUR = {"jour": AUJ, "total_kwh": 31.804, "hc_kwh": 24.2041, "hp_kwh": 7.6, "detail": {}, "cout": 4.5412, "cout_hc": 3.2841,
        "cout_hp": 1.2571, "couleur": "BLEU", "source_couleur": "ltarf", "pmax_va": 5230.0,
        "pmax_heure": datetime(2026, 12, 8, 6, 12, tzinfo=UTC), "complet": False}


def publier(monkeypatch, jour, **options):
    monkeypatch.setattr(svc, "aujourd_hui", lambda: AUJ)
    s = svc.Service(Config(prm="12345678901234", publier_statistiques=False, **options), FausseBase(), FauxHA())
    if jour:
        s.base.j[AUJ] = jour
    asyncio.run(s.publier())
    return s.ha.ecrits


def test_capteur(monkeypatch):
    ecrits = publier(monkeypatch, JOUR)
    etat, a = ecrits["sensor.tic_linky_12345678901234_today"]
    assert etat == 31.8
    assert (a["jour"], a["hc_kwh"], a["hp_kwh"], a["cout"], a["cout_hc"], a["cout_hp"], a["couleur"]) == (
        "2026-12-08", 24.204, 7.6, 4.54, 3.28, 1.26, "BLEU")
    assert a["pmax_heure"] == "2026-12-08T07:12:00"
    principal = ecrits["sensor.tic_linky_12345678901234_consumption"][1]
    assert principal["today_entity"] == "sensor.tic_linky_12345678901234_today"


@pytest.mark.parametrize("jour", [None, {**JOUR, "total_kwh": None}])
def test_sans_releve(monkeypatch, jour):
    assert list(publier(monkeypatch, jour)) == ["sensor.tic_linky_12345678901234_consumption"]


def test_prix_inconnus(monkeypatch):
    a = publier(monkeypatch, {**JOUR, "cout": None, "cout_hc": None, "cout_hp": None, "pmax_heure": None})
    a = a["sensor.tic_linky_12345678901234_today"][1]
    assert a["cout"] is None and a["pmax_heure"] is None


def test_nom_personnalise(monkeypatch):
    assert "sensor.linky_pac_today" in publier(monkeypatch, JOUR, nom_capteur="linky_pac")
    assert "sensor.pac_linky_1_today" in publier(monkeypatch, JOUR, nom_capteur="sensor.pac_linky_1_consumption")
