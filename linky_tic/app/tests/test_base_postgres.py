"""Base PostgreSQL réelle : migrations, enregistrements, priorité des couleurs, cumuls, service complet.

Lancé seulement si un PostgreSQL est disponible : variable LINKY_TIC_TEST_DSN, ou paquet `pgserver`
(PostgreSQL portable, pip install pgserver) qui en démarre un dans un dossier temporaire.
"""

import asyncio
import os
from datetime import date

import pytest

from linky_tic import service as svc
from linky_tic.config import Config
from linky_tic.prix import LignePrix
from linky_tic.db import Base
from linky_tic.facturation import Taux
from linky_tic.mensuel import Contrat

from .test_service import FauxHA


@pytest.fixture(scope="module")
def dsn(tmp_path_factory):
    if os.environ.get("LINKY_TIC_TEST_DSN"):
        yield os.environ["LINKY_TIC_TEST_DSN"]
        return
    pgserver = pytest.importorskip("pgserver")
    serveur = pgserver.get_server(str(tmp_path_factory.mktemp("pg")), cleanup_mode="stop")
    serveur.psql("CREATE DATABASE linky_tic_test;")
    serveur.psql("CREATE ROLE grafana_ro;")  # comme run.sh quand grafana_password est renseigné
    yield serveur.get_uri("linky_tic_test")
    serveur.cleanup()


def executer(coro):
    return asyncio.run(coro)


def test_service_complet_sur_postgres(dsn, monkeypatch):
    monkeypatch.setattr(svc, "aujourd_hui", lambda: date(2026, 12, 8))

    async def scenario():
        base = await Base.ouvrir(dsn)
        try:
            await base.migrer()  # deuxième passage : rien à refaire
            ha = FauxHA()
            # grille choisie dans « Mon offre » avant le calcul (EDF Tempo du 1er août 2026)
            await base.enregistrer_prix([LignePrix(date(2000, 1, 1), c, t, p) for c, t, p in [
                ("BLEU", "HC", 0.1356), ("BLEU", "HP", 0.1654), ("BLANC", "HC", 0.1536), ("BLANC", "HP", 0.1921),
                ("ROUGE", "HC", 0.1615), ("ROUGE", "HP", 0.7295)]])
            s = svc.Service(Config(), base, ha)
            await s.demarrer()
            await s.publier()
            # couleur déduite des index : ne remplace pas une couleur du STGE
            await base.noter_couleur(date(2026, 12, 7), "BLEU", "index")
            couleurs = await base.couleurs(date(2026, 12, 6), date(2026, 12, 8))
            jours = await base.jours(date(2026, 12, 1), date(2026, 12, 8))
            n = await base.compter()
            # rattrapage au redémarrage : aucun doublon
            await s.importer()
            n2 = await base.compter()
            cumul = await base.cumul_horaire(svc.ORIGINE_STATISTIQUES)
            prix = await base.lignes_prix()
            async with base.pool.acquire() as c:
                droits = {t: await c.fetchval("SELECT has_table_privilege('grafana_ro', $1, 'SELECT')", t)
                          for t in ("jour", "courbe_30min", "mensualite", "taux_taxes", "etat")}
            assert droits == {"jour": True, "courbe_30min": True, "mensualite": True, "taux_taxes": True, "etat": False}
            assert [(t.debut, t.accise) for t in await base.taux()][-3:] == [  # migrations 005 et 006
                (date(2025, 8, 1), 2.998), (date(2026, 2, 1), 3.085), (date(2026, 8, 1), 3.062)]
            await base.enregistrer_abonnement(date(2026, 10, 13), 15.8)
            assert (date(2026, 10, 13), 15.8) in await base.abonnements()
            await base.supprimer_abonnement(date(2026, 10, 13))
            assert (date(2026, 10, 13), 15.8) not in await base.abonnements()
            await base.enregistrer_taux(Taux(date(2027, 2, 1), 3.2, 20, 20))
            assert len(await base.taux()) == 7
            await base.supprimer_taux(date(2027, 2, 1))
            await base.enregistrer_contrat(Contrat(date(2026, 10, 1), 90.0, 18.5))
            await base.enregistrer_contrat(Contrat(date(2026, 10, 1), 95.0, 18.5))
            assert await base.contrats() == [Contrat(date(2026, 10, 1), 95.0, 18.5)]
            await base.supprimer_contrat(date(2026, 10, 1))
            assert await base.contrats() == []
            return ha, couleurs, jours, n, n2, cumul, prix
        finally:
            await base.fermer()

    ha, couleurs, jours, n, n2, cumul, prix = executer(scenario())
    assert couleurs[date(2026, 12, 7)] == ("ROUGE", "stge")
    assert couleurs[date(2026, 12, 6)] == ("BLEU", "index")
    j7 = next(j for j in jours if j["jour"] == date(2026, 12, 7))
    assert j7["total_kwh"] == pytest.approx(11.077, abs=0.01)
    assert j7["detail"]["ROUGE"]["HP"] == pytest.approx(5.574, abs=0.001)
    assert j7["cout"] == pytest.approx(4.83, abs=0.01)
    assert j7["pmax_va"] == 5200 and j7["pmax_depasse"] is False
    assert n["easf01"] == 38 and n == n2
    assert cumul[("ROUGE", "HP")][-1][2] == pytest.approx(501.409 - 484.244, abs=0.01)
    assert len(prix) == 6
    etat, attributs = ha.ecrits["sensor.tic_linky_12345678901234_consumption"]
    assert etat == pytest.approx(11.08, abs=0.01)
    assert attributs["dailyweek_Tempo"].startswith("RED,BLUE,WHITE")


def test_requetes_grafana_et_plages_hc_sur_postgres(dsn, monkeypatch):
    """Chaque requête du tableau de bord Grafana fourni (grafana/linky-tic.json) tourne sur le vrai schéma ;
    les plages HC du distributeur sont lues dans les valeurs STGE enregistrées."""
    import json
    import re
    from datetime import datetime, timedelta
    from pathlib import Path

    from linky_tic.tarifs import PARIS

    tableau = json.loads((Path(__file__).parents[3] / "grafana" / "linky-tic.json").read_text(encoding="utf-8"))
    requetes = [c["rawSql"] for p in tableau["panels"] for c in p["targets"]]
    a, b = "'2026-11-01T00:00:00+01:00'::timestamptz", "'2026-12-31T00:00:00+01:00'::timestamptz"

    def macros(sql: str) -> str:
        sql = sql.replace("$__timeFrom()", a).replace("$__timeTo()", b)
        return re.sub(r"\$__timeFilter\((\w+)\)", rf"\1 BETWEEN {a} AND {b}", sql)

    maintenant = datetime(2026, 12, 9, 12, 0, tzinfo=PARIS)
    monkeypatch.setattr(svc, "maintenant", lambda: maintenant)

    async def scenario():
        base = await Base.ouvrir(dsn)
        try:
            async with base.pool.acquire() as c:
                await c.execute("INSERT INTO jour (jour, total_kwh, hc_kwh, hp_kwh, cout, pmax_va, couleur) "
                                "VALUES ('2026-12-01', 12, 5, 7, 2.5, 4200, 'BLANC') ON CONFLICT DO NOTHING")
                await c.execute("INSERT INTO couleur_tempo (jour, couleur, source) VALUES ('2026-12-01', 'BLANC', 'stge') "
                                "ON CONFLICT DO NOTHING")
                await c.execute("INSERT INTO courbe_30min (debut, kwh, w_ccasn, tarif) VALUES "
                                "('2026-12-01T10:00:00+01:00', 0.4, 800, 'HP') ON CONFLICT DO NOTHING")
                resultats = [await c.fetch(macros(sql)) for sql in requetes]
            # STGE : index distributeur 3 (heures creuses) de 22 h à 6 h, 4 le reste du temps, sur 6 jours
            textes = []
            for k in range(6):
                j = (maintenant - timedelta(days=6 - k)).date()
                textes.append((datetime(j.year, j.month, j.day, 6, 0, tzinfo=PARIS), format(3 << 14, "08X")))
                textes.append((datetime(j.year, j.month, j.day, 22, 0, tzinfo=PARIS), format(2 << 14, "08X")))
            await base.ajouter_textes("stge", textes, "temps_reel")
            s = svc.Service(Config(), base, FauxHA())
            plages = await s.plages_hc_detectees()
            taille = await base.taille()
            assert taille["octets"] > 0 and taille["tables"] and taille["releves_30_jours"] >= 12
            return resultats, plages
        finally:
            await base.fermer()

    resultats, plages = executer(scenario())
    assert len(resultats) == len(requetes) >= 10
    assert all(r for r in resultats)  # chaque panneau a au moins une ligne
    assert plages == "22:00-06:00"


def test_maxima_journaliers_eait_sur_postgres(dsn):
    from datetime import datetime

    from linky_tic.tarifs import PARIS

    async def scenario():
        base = await Base.ouvrir(dsn)
        try:
            await base.supprimer_source("test_eait")
            t = lambda j, h, mi=0: datetime(2026, 6, j, h, mi, tzinfo=PARIS)  # noqa: E731
            # Minuit pile clôt la veille (relevé journalier importé) ; la journée du 2 monte de 100 à 112
            await base.ajouter_releves("eait", [(t(2, 0), 100.0), (t(2, 13), 106.0), (t(2, 23, 59), 112.0),
                                                (t(3, 0), 112.0), (t(3, 12), 118.0)], "test_eait")
            m = dict(await base.maxima_journaliers("eait"))
            assert m[date(2026, 6, 1)] == 100.0 and m[date(2026, 6, 2)] == 112.0 and m[date(2026, 6, 3)] == 118.0
        finally:
            await base.supprimer_source("test_eait")
            await base.fermer()

    executer(scenario())


def test_couleurs_relevees_remplacees_sur_postgres(dsn):
    from datetime import datetime

    from linky_tic.tarifs import PARIS

    async def scenario():
        base = await Base.ouvrir(dsn)
        try:
            j1, j2, j3 = date(2030, 1, 6), date(2030, 1, 7), date(2030, 1, 8)
            await base.noter_couleur(j1, "ROUGE", "stge")
            await base.noter_couleur(j2, "BLANC", "manuel")
            await base.noter_couleur(j3, "BLEU", "edf")
            await base.ajouter_textes("stge", [(datetime(2030, 1, 6, 12, tzinfo=PARIS), "013AC401")], "test")
            assert (await base.textes("stge"))[-1][1] == "013AC401"
            await base.remplacer_couleurs_relevees({j1: ("BLEU", "stge"), j2: ("ROUGE", "stge"), j3: ("BLANC", "stge")})
            c = await base.couleurs(j1, j3)
            assert c[j1] == ("BLEU", "stge") and c[j2] == ("BLANC", "manuel") and c[j3] == ("BLANC", "stge")
        finally:
            async with base.pool.acquire() as cx:
                await cx.execute("DELETE FROM couleur_tempo WHERE jour >= '2030-01-01'")
                await cx.execute("DELETE FROM releve_texte WHERE source = 'test'")
            await base.fermer()

    executer(scenario())
