"""Historique collé depuis MyElectricalData : lecture du texte, jours sans mesure remplis, jours mesurés intacts."""
import asyncio
import json
from datetime import date, timedelta

import pytest

from linky_tic import import_med
from linky_tic import service as svc
from linky_tic.config import Config
from linky_tic.db import Base
from linky_tic.prix import LignePrix

from .test_base_postgres import dsn as dsn  # noqa: PLC0414 : base PostgreSQL partagée
from .test_service import FauxHA

AUJ = date(2026, 12, 8)


def annee(debut: date, fin: date, wh=27150, **champs) -> str:
    """Même forme que le bouton d'une année dans MyElectricalData."""
    n = (fin - debut).days + 1
    lectures = [{"date": (debut + timedelta(days=i)).isoformat(), "value_raw": wh, "interval_length": "P1D", "value_wh": wh}
                for i in range(n)]
    return json.dumps({"year": str(debut.year), "startDate": f"{debut:%d/%m/%Y}", "endDate": f"{fin:%d/%m/%Y}",
                       "consommation_kwh": n * wh / 1000, "consommation_wh": n * wh, "unit_raw": "Wh",
                       "interval_length": "P1D", "interval_readings": lectures, "total_readings": n, **champs}, indent=2)


def test_plusieurs_annees_collees():
    texte = annee(date(2022, 1, 1), date(2022, 12, 31)) + "\n\n" + annee(date(2023, 1, 1), date(2023, 12, 31), 30000)
    d = import_med.lire(texte, AUJ)
    assert len(d.jours) == 730 and d.jours[date(2022, 5, 1)] == 27.15 and d.jours[date(2023, 5, 1)] == 30.0
    # La même année collée deux fois n'est pas comptée en double
    assert import_med.lire(texte + texte, AUJ).jours == d.jours


def test_jours_vides_futurs_ou_impossibles():
    a = json.loads(annee(date(2026, 12, 5), date(2026, 12, 9)))
    a["interval_readings"][0]["value_wh"] = 0
    a["interval_readings"] += [{"date": "2026-13-40", "value_wh": 1}, {"date": "2026-12-01", "value_wh": 9e9}, "x",
                               {"date": "2026-12-02", "value_wh": None}, {"date": "2026-12-03", "value_wh": float("nan")}]
    d = import_med.lire(json.dumps(a), AUJ)
    assert sorted(d.jours) == [date(2026, 12, 6), date(2026, 12, 7)]  # le 8 est aujourd'hui
    assert d.ecartes == 8


def test_courbe_sommee_par_jour():
    a = json.loads(annee(date(2025, 1, 1), date(2025, 1, 1)))
    a["interval_readings"] = [{"date": "2025-01-01", "interval_length": "PT30M", "value_wh": 500}] * 48
    assert import_med.lire(json.dumps(a), AUJ).jours == {date(2025, 1, 1): 24.0}


@pytest.mark.parametrize(("texte", "message"), [
    ('[{"year": "2023", "consommation": 9956000}]', "totaux annuels"),
    ('{"year": "2023", "production_kwh": 12, "interval_readings": [{"date": "2023-01-01", "value_wh": 5}]}', "production"),
    ('{"year": "2023", "consommation_kwh": 1, "interval_rea', "incomplète"),
    ("bonjour", "illisible"), ("[" * 100000, "illisible"), ("42", "non reconnues"),
    ('{"consommation_kwh": 0, "interval_readings": []}', "Aucun jour"), ("", "Aucun jour"),
])
def test_textes_refuses(texte, message):
    with pytest.raises(ValueError, match=message):
        import_med.lire(texte, AUJ)


async def _service(dsn, option):
    base = await Base.ouvrir(dsn)
    async with base.pool.acquire() as c:
        await c.execute("TRUNCATE jour, releve, releve_texte, conso_journaliere, grille_prix, couleur_tempo, conso_horaire, etat")
    await base.enregistrer_prix([LignePrix(date(2023, 1, 1), c, t, 0.2) for c in ("BLEU", "BLANC", "ROUGE") for t in ("HC", "HP")])
    s = svc.Service(Config(option_tarifaire=option), base, FauxHA())
    await s.demarrer()
    return base, s


@pytest.mark.parametrize("option", ["BASE", "HC", "TEMPO"])
def test_seuls_les_jours_sans_mesure_sont_remplis(dsn, monkeypatch, option):
    monkeypatch.setattr(svc, "aujourd_hui", lambda: AUJ)

    async def scenario():
        base, s = await _service(dsn, option)
        try:
            tout = (date(2020, 1, 1), AUJ)
            avant = {j["jour"]: j for j in await base.jours(*tout) if j["total_kwh"] is not None}
            assert avant  # jours mesurés par le ZLinky
            r = await s.importer_med(annee(date(2022, 12, 1), date(2022, 12, 31)), attendre=True)
            assert r["jours_repris"] == 31 and r["sans_prix"] == 31  # aucun prix avant 2023
            r = await s.importer_med(annee(date(2023, 1, 1), AUJ - timedelta(days=1)), attendre=True)
            assert r["jours_repris"] + r["jours_mesures"] == r["jours_lus"] and r["jours_compares"] <= r["jours_mesures"] and r["jours_repris"] > 1000
            apres = {j["jour"]: j for j in await base.jours(*tout) if j["total_kwh"] is not None}
            sans_maj = lambda j: {k: v for k, v in j.items() if k != "maj"}  # noqa: E731
            assert all(sans_maj(apres[j]) == sans_maj(l) for j, l in avant.items())  # rien de mesuré n'a changé
            assert date(2022, 12, 5) in apres  # la première année collée est restée
            j = apres[date(2023, 6, 1)]
            assert j["total_kwh"] == 27.15 and j["source_total"] == "med" and j["complet"]
            if option == "BASE":
                assert (j["hc_kwh"], j["hp_kwh"], j["cout"]) == (0, 27.15, 5.43) and j["detail"] == {"BLEU": {"HP": 27.15}}
            else:
                assert j["hc_kwh"] is j["hp_kwh"] is j["cout"] is j["detail"] is None
            # Nouveau prix : le recalcul complet garde les jours importés et met leur coût à jour
            await base.enregistrer_prix([LignePrix(date(2023, 1, 1), "BLEU", "HP", 0.3)])
            await s.recalculer_tout()
            j = (await base.jours(date(2023, 6, 1), date(2023, 6, 1)))[0]
            assert j["total_kwh"] == 27.15 and j["cout"] == (8.145 if option == "BASE" else None)
            assert (await s.bilan_med())["du"] == date(2022, 12, 1)
            # Bilans et publication acceptent ces jours sans répartition
            await s.publier()
            assert (await s.jours_modele(date(2023, 6, 1), date(2023, 6, 1)))[date(2023, 6, 1)].total == 27.15
            # Un jour mesuré ensuite reprend la main
            await base.ajouter_releves("easf01", [], "x")
            await s.oublier_med(attendre=True)
            fin = {j["jour"] for j in await base.jours(*tout) if j["total_kwh"] is not None}
            assert fin == set(avant) and await s.bilan_med() is None
        finally:
            await base.fermer()

    asyncio.run(scenario())


def test_un_import_edf_ensuite_remplace_les_totaux(dsn, monkeypatch):
    """Courbe EDF importée après MyElectricalData : elle est plus précise, ses jours la suivent."""
    monkeypatch.setattr(svc, "aujourd_hui", lambda: AUJ)

    async def scenario():
        base, s = await _service(dsn, "BASE")
        try:
            await s.importer_med(annee(date(2026, 1, 1), date(2026, 1, 31)), attendre=True)
            d0 = svc.bornes_jour(date(2026, 1, 10))[0]
            from linky_tic.import_edf import DonneesEdf
            courbe = {d0 + timedelta(minutes=30 * i): 1000.0 for i in range(48)}
            await s.importer_donnees_edf(DonneesEdf(courbe=courbe), attendre=True)
            j9, j10 = await base.jours(date(2026, 1, 9), date(2026, 1, 10))
            assert (j9["total_kwh"], j9["source_total"]) == (27.15, "med")
            assert (j10["total_kwh"], j10["source_total"]) == (24.0, None)
        finally:
            await base.fermer()

    asyncio.run(scenario())
