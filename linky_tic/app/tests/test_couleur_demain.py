"""Couleur de demain : celle du compteur (STGE) d'abord, sinon celle publiée par RTE (open data tempoLight)."""

import asyncio
from datetime import date, datetime

from linky_tic import rte
from linky_tic import service as svc
from linky_tic.config import Config
from linky_tic.stge import couleur_demain, decoder_stge
from linky_tic.tarifs import PARIS

from .test_service import FausseBase, FauxHA

SANS_DEMAIN = decoder_stge("833AD401")  # jour ROUGE, demain non annoncé (08/12/2026 avant 20 h)
AVEC_DEMAIN = decoder_stge("AF3AD401")  # jour ROUGE, demain ROUGE (07/12/2026 après 20 h)
# Réponse réelle de tempoLight le 08/12/2026 à 17 h 40
TEMPO_LIGHT = {"values": {"2026-12-08": "RED", "2026-12-08-fallback": "false", "2026-12-09": "WHITE", "2026-12-09-fallback": "false"}}


def t(s: str) -> datetime:
    return datetime.fromisoformat(s).replace(tzinfo=PARIS)


def test_lecture_tempo_light():
    assert rte.lire_tempo(TEMPO_LIGHT) == {date(2026, 12, 8): "ROUGE", date(2026, 12, 9): "BLANC"}
    assert rte.lire_tempo({"values": {"2026-12-10": "UNKNOWN", "x": "RED"}}) == {}
    assert rte.lire_tempo({}) == {}


def test_le_compteur_passe_avant_rte():
    c = rte.lire_tempo({"values": {"2026-12-08": "WHITE"}})
    assert couleur_demain(AVEC_DEMAIN, c, t("2026-12-07T20:30")) == ("ROUGE", "compteur")


def test_annonce_rte_avant_20_h():
    assert couleur_demain(SANS_DEMAIN, rte.lire_tempo(TEMPO_LIGHT), t("2026-12-08T17:38")) == ("BLANC", "rte")


def test_jour_tempo_entre_minuit_et_6_h():
    # à 3 h le 09/12, le jour Tempo en cours est encore le 08/12 : « demain » est le 09/12
    assert couleur_demain(SANS_DEMAIN, rte.lire_tempo(TEMPO_LIGHT), t("2026-12-09T03:00")) == ("BLANC", "rte")
    # à 7 h le 09/12, demain est le 10/12, pas encore publié
    assert couleur_demain(SANS_DEMAIN, rte.lire_tempo(TEMPO_LIGHT), t("2026-12-09T07:00")) == (None, None)
    assert couleur_demain(None, {}, t("2026-12-08T17:38")) == (None, None)


def test_service_actualise_et_note_les_echecs_une_fois(monkeypatch):
    async def scenario():
        s = svc.Service(Config(), FausseBase(), FauxHA())
        reponses = [OSError("hors ligne"), OSError("hors ligne"), rte.lire_tempo(TEMPO_LIGHT)]

        async def faux(url=rte.URL_TEMPO):
            r = reponses.pop(0)
            if isinstance(r, Exception):
                raise r
            return r

        monkeypatch.setattr(rte, "telecharger", faux)
        monkeypatch.setattr(svc, "aujourd_hui", lambda: date(2026, 12, 8))
        assert not await s.actualiser_rte()
        assert not await s.actualiser_rte()
        assert await s.actualiser_rte()
        assert s.rte_couleurs[date(2026, 12, 9)] == "BLANC"
        messages = [j["message"] for j in s.journal]
        assert sum("non disponibles" in m for m in messages) == 1 and any("de nouveau" in m for m in messages)
    asyncio.run(scenario())
