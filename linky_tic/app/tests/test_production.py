"""Production injectée (EAIT) et revenu du contrat de rachat EDF OA."""
import asyncio
from datetime import date

import pytest

from linky_tic import production as prod
from linky_tic import service as svc
from linky_tic.config import Config

from .test_service import FausseBase, FauxHA


def test_energie_par_jour_depuis_les_maxima():
    maxima = [(date(2026, 6, 1), 100.0), (date(2026, 6, 2), 112.5), (date(2026, 6, 3), 120.0),
              (date(2026, 6, 6), 150.0)]  # 4 et 5 juin sans relevé : l'énergie du trou tombe le 6
    assert prod.energie_depuis_maxima(maxima) == {date(2026, 6, 2): 12.5, date(2026, 6, 3): 7.5, date(2026, 6, 6): 30.0}
    # Valeur parasite plus basse : ignorée, la référence reste la plus haute
    assert prod.energie_depuis_maxima([(date(2026, 6, 1), 100.0), (date(2026, 6, 2), 90.0), (date(2026, 6, 3), 104.0)]) \
        == {date(2026, 6, 3): 4.0}


def test_tarifs_dates_et_annees_de_contrat():
    c = prod.ContratRachat(date(2023, 7, 15), [(date(2023, 7, 15), 0.13), (date(2024, 7, 15), 0.1269)])
    assert c.prix(date(2023, 7, 14)) is None and c.prix(date(2024, 1, 1)) == 0.13 and c.prix(date(2025, 3, 1)) == 0.1269
    assert c.annee(date(2025, 3, 1)) == (date(2024, 7, 15), date(2025, 7, 15))
    assert c.annee(date(2025, 7, 15)) == (date(2025, 7, 15), date(2026, 7, 15))
    assert prod.ContratRachat(date(2024, 2, 29)).annee(date(2025, 3, 1)) == (date(2025, 2, 28), date(2026, 2, 28))
    assert prod.ContratRachat.depuis(c.en_dict()) == c


def test_bilan_revenu_par_annee_de_contrat():
    c = prod.ContratRachat(date(2025, 7, 15), [(date(2025, 7, 15), 0.10), (date(2026, 7, 15), 0.12)])
    jours = {date(2026, 7, 14): 10.0, date(2026, 7, 15): 20.0, date(2026, 7, 16): 5.0}
    b = prod.bilan(jours, c, date(2026, 7, 16))
    a1, a2 = b["annees"]
    assert (a1["debut"], a1["kwh"], a1["euros"]) == (date(2025, 7, 15), 10.0, 1.0)
    assert (a2["debut"], a2["kwh"], a2["euros"]) == (date(2026, 7, 15), 25.0, 3.0)
    r = b["resume"]
    assert r["aujourdhui"]["kwh"] == 5.0 and r["hier"]["euros"] == 2.4 and r["annee"]["kwh"] == 25.0 and r["prix_actuel"] == 0.12
    assert b["mois"][0]["mois"] == "2026-07" and b["mois"][0]["kwh"] == 35.0
    # Sans tarif : kWh comptés, revenu inconnu
    b = prod.bilan(jours, prod.ContratRachat(), date(2026, 7, 16))
    assert b["resume"]["mois"]["euros"] is None and b["annees"] == [] and b["resume"]["annee"]["debut"] == date(2026, 1, 1)


def test_saisie_du_contrat():
    c = prod.valider_contrat({"mise_en_service": "2023-07-15", "tarifs": [{"debut": "2024-07-15", "prix": "0,1269"},
                                                                          {"debut": "", "prix": ""}, {"debut": "2023-07-15", "prix": 0.13}]})
    assert c.tarifs == [(date(2023, 7, 15), 0.13), (date(2024, 7, 15), 0.1269)]
    with pytest.raises(ValueError):
        prod.valider_contrat({"tarifs": [{"debut": "2024-07-15", "prix": "12"}]})
    with pytest.raises(ValueError):
        prod.valider_contrat({"tarifs": [{"debut": "15/07/2024", "prix": "0.1"}]})


def test_service_production(monkeypatch):
    monkeypatch.setattr(svc, "aujourd_hui", lambda: date(2026, 6, 3))

    async def scenario():
        base = FausseBase()

        async def maxima(g):
            return [(date(2026, 6, 1), 100.0), (date(2026, 6, 2), 112.0), (date(2026, 6, 3), 118.0)] if g == "eait" else []

        base.maxima_journaliers = maxima
        s = svc.Service(Config(), base, FauxHA())
        await s.enregistrer_contrat_rachat({"mise_en_service": "2026-01-01", "tarifs": [{"debut": "2026-01-01", "prix": "0.1"}]})
        p = await s.production()
        assert p["disponible"] and p["resume"]["aujourdhui"]["kwh"] == 6.0 and p["resume"]["annee"]["euros"] == 1.8
        c = await s.contenu_mqtt()
        assert c["production"]["hier"] == 12.0 and c["production"]["prix_rachat"] == 0.1

        async def rien(g):
            return []

        base.maxima_journaliers = rien
        s._production_cache = None
        assert (await s.production())["disponible"] is False

    asyncio.run(scenario())
