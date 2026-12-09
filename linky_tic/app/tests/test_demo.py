"""Mode démo : calendrier Tempo et données fictives crédibles, base remplie sans Home Assistant."""

import asyncio
from datetime import UTC, date, datetime

import pytest

from linky_tic import demo
from linky_tic import service as svc
from linky_tic.config import Config
from linky_tic.stge import decoder_stge

from .test_service import FausseBase


def test_calendrier_d_une_saison():
    c = demo.calendrier_tempo(date(2025, 9, 1), date(2026, 8, 31))
    assert len(c) == 365
    assert sum(v == "ROUGE" for v in c.values()) == 22 and sum(v == "BLANC" for v in c.values()) == 43
    assert all(j.month in (12, 1, 2) and j.weekday() < 5 for j, v in c.items() if v == "ROUGE")
    assert all(j.weekday() != 6 for j, v in c.items() if v == "BLANC")
    assert c == demo.calendrier_tempo(date(2025, 9, 1), date(2026, 8, 31))  # reproductible


def test_donnees_credibles():
    d = demo.donnees_demo(datetime(2026, 2, 1, tzinfo=UTC), jours=60)
    assert len(d.courbe) == 60 * 48 + 2  # 60 jours pleins, plus 0 h - 1 h (heure de Paris) le 1er février
    jours = sorted(d.index)
    conso = [sum(d.index[b]) - sum(d.index[a]) for a, b in zip(jours, jours[1:])]
    assert 15 < sum(conso) / len(conso) < 60  # kWh par jour d'hiver, foyer chauffé à l'électricité
    assert all(v > 0 for v in d.pmax.values())


def test_stge_fictif():
    s = decoder_stge(demo.stge_demo("ROUGE", "BLANC"))
    assert (s.couleur_jour, s.couleur_demain, s.mode_standard) == ("ROUGE", "BLANC", True)
    assert decoder_stge(demo.stge_demo("BLEU", None)).couleur_demain is None


def test_preparer_remplit_la_base_sans_home_assistant(monkeypatch):
    monkeypatch.setattr(svc, "aujourd_hui", lambda: datetime.now(UTC).date())
    async def scenario():
        base = FausseBase()
        cfg = demo.config_demo(Config())
        ha = demo.HADemo(demo.calendrier_tempo(date(2024, 1, 1), date(2030, 1, 1)))
        s = svc.Service(cfg, base, ha)
        await ha.connecter()
        await demo.preparer(s, jours=20)
        return s, base
    s, base = asyncio.run(scenario())
    assert s.prm == demo.PRM_DEMO and s.cfg.publier_capteur is False
    jours = [v for v in base.j.values() if v["total_kwh"]]
    assert len(jours) >= 19 and all(v["cout"] for v in jours)
    assert len(base.prix) >= 6 and base.ab  # offre EDF Tempo appliquée
    assert s.resume_instantane()["mode_demo"] is True
