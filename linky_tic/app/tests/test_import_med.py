"""Historique collé depuis MyElectricalData : lecture du texte, jours sans mesure remplis, jours mesurés intacts."""
import asyncio
import io
import json
import secrets
import sqlite3
import tarfile
from contextlib import closing
from datetime import date, timedelta
from pathlib import Path

import pytest
from aiohttp import FormData
from aiohttp.test_utils import TestClient, TestServer

from linky_tic import import_med
from linky_tic import service as svc
from linky_tic.config import Config
from linky_tic.db import Base
from linky_tic.prix import LignePrix
from linky_tic.web import application

from .test_base_postgres import dsn as dsn  # noqa: PLC0414 : base PostgreSQL partagée
from .test_service import FausseBase, FauxHA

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


def _base_v1(chemin, compteurs, colonnes=True):
    """« cache.db » de MyElectricalData v1 : dates en texte avec l'heure, jours en échec notés 0 ou marqués."""
    with closing(sqlite3.connect(chemin)) as c:
        c.execute("CREATE TABLE config (key TEXT, value TEXT)")
        if colonnes:
            c.execute("CREATE TABLE consumption_daily (id TEXT PRIMARY KEY, usage_point_id TEXT, date DATETIME, value INTEGER, "
                      "blacklist INTEGER DEFAULT 0, fail_count INTEGER DEFAULT 0)")
            for pdl, wh in compteurs.items():
                lignes = [(date(2022, 1, 1) + timedelta(days=i), wh, 0, 0) for i in range(730)]
                lignes += [(date(2024, 1, 1), 0, 0, 1), (date(2024, 1, 2), 5000, 1, 0), (date(2024, 1, 3), 5000, 0, 2), (AUJ, 100, 0, 0)]
                c.executemany("INSERT INTO consumption_daily VALUES (?, ?, ?, ?, ?, ?)",
                              [(f"{pdl}{j}", pdl, f"{j} 00:00:00.000000", v, b, e) for j, v, b, e in lignes])
        c.commit()
    return chemin


def test_base_v1(tmp_path):
    f = _base_v1(tmp_path / "cache d'essai é#1.db", {"00000000000001": 27150})
    avant = f.read_bytes()
    d = import_med.lire_base(f, AUJ)
    assert len(d.jours) == 730 and set(d.jours.values()) == {27.15} and d.ecartes == 4
    assert min(d.jours) == date(2022, 1, 1) and max(d.jours) == date(2023, 12, 31)
    assert f.read_bytes() == avant and [p.name for p in tmp_path.iterdir()] == [f.name]


def test_base_v2(tmp_path):
    """« myelectricaldata.db » en mode WAL : seuls les totaux journaliers sont lus, pas la courbe."""
    f = tmp_path / "myelectricaldata.db"
    with closing(sqlite3.connect(f)) as c:
        c.execute("PRAGMA journal_mode=WAL")
        c.execute("CREATE TABLE consumption_data (id TEXT, usage_point_id TEXT, date DATE, granularity TEXT, interval_start TEXT, value INTEGER)")
        c.executemany("INSERT INTO consumption_data VALUES (?, '00000000000001', '2023-05-01', ?, ?, ?)",
                      [("a", "daily", None, 24000), ("b", "detailed", "00:00", 500), ("c", "detailed", "00:30", 700)])
        c.commit()
    assert import_med.lire_base(f, AUJ).jours == {date(2023, 5, 1): 24.0}


def test_base_plusieurs_compteurs(tmp_path):
    f = _base_v1(tmp_path / "cache.db", {"00000000000001": 10000, "00000000000002": 20000})
    assert set(import_med.lire_base(f, AUJ, "00000000000002").jours.values()) == {20.0}
    with pytest.raises(ValueError, match="2 compteurs") as e:
        import_med.lire_base(f, AUJ, "00000000000003")
    assert "00000" not in str(e.value)  # aucun numéro de compteur dans le message


def test_bases_refusees(tmp_path):
    f = tmp_path / "x.db"
    f.write_bytes(b"")
    for contenu in (b"", b"bonjour", b"PK\x03\x04" * 50):
        f.write_bytes(contenu)
        with pytest.raises(ValueError, match="pas une base"):
            import_med.lire_base(f, AUJ)
    with pytest.raises(ValueError, match="Aucune consommation"):
        import_med.lire_base(_base_v1(tmp_path / "vide.db", {}, colonnes=False), AUJ)
    with pytest.raises(ValueError, match="Aucun jour"):
        import_med.lire_base(_base_v1(tmp_path / "sans_jour.db", {}), AUJ)
    entiere = _base_v1(tmp_path / "ok.db", {"00000000000001": 27150}).read_bytes()
    f.write_bytes(entiere[:len(entiere) // 3])
    with pytest.raises(ValueError, match="illisible"):
        import_med.lire_base(f, AUJ)


def _tar(chemin, fichiers, mode="w"):
    with tarfile.open(chemin, mode) as t:
        for nom, contenu in fichiers.items():
            i = tarfile.TarInfo(nom)
            i.size = len(contenu)
            t.addfile(i, io.BytesIO(contenu))
    return chemin


def _sauvegarde(tmp_path, fichiers, slug="db21ed7f_enedisgateway2mqtt", compressee=True):
    """Sauvegarde Home Assistant : une archive par add-on, dans une archive qui contient backup.json."""
    ext = ".tar.gz" if compressee else ".tar"
    dedans = _tar(tmp_path / "dedans", fichiers, "w:gz" if compressee else "w").read_bytes()
    autre = _tar(tmp_path / "autre", {"data/cache.db": b"base d'un autre add-on"}, "w:gz").read_bytes()
    return _tar(tmp_path / "sauvegarde.tar", {"./backup.json": b"{}", "a0d7b954_autre.tar.gz": autre, f"{slug}{ext}": dedans})


def _base_v2(chemin, jours):
    with closing(sqlite3.connect(chemin)) as c:
        c.execute("CREATE TABLE consumption_data (usage_point_id TEXT, date DATE, granularity TEXT, value INTEGER)")
        c.executemany("INSERT INTO consumption_data VALUES ('00000000000001', ?, 'daily', ?)", [(str(j), v) for j, v in jours.items()])
        c.commit()
    return chemin


@pytest.mark.parametrize("compressee", [True, False])
def test_sauvegarde_v1_et_v2(tmp_path, compressee):
    """Les deux bases sont réunies ; pour un même jour, la v2 prime."""
    v1 = _base_v1(tmp_path / "v1", {"00000000000001": 27150}).read_bytes()
    v2 = _base_v2(tmp_path / "v2", {date(2023, 12, 31): 30000, date(2025, 1, 1): 31000}).read_bytes()
    s = _sauvegarde(tmp_path, {"data/options.json": b"{}", "data/myelectricaldata.db": v2,
                               "config/myelectricaldata/cache.db": v1}, compressee=compressee)
    avant = sorted(p.name for p in tmp_path.iterdir())
    d = import_med.lire_fichier(s, AUJ)
    assert len(d.jours) == 731 and d.jours[date(2023, 12, 31)] == 30.0 and d.jours[date(2022, 1, 1)] == 27.15
    assert sorted(p.name for p in tmp_path.iterdir()) == avant  # rien ne reste de l'extraction


def test_sauvegarde_avec_une_base_vide(tmp_path):
    v1 = _base_v1(tmp_path / "v1", {"00000000000001": 27150}).read_bytes()
    v2 = _base_v2(tmp_path / "v2", {}).read_bytes()
    assert len(import_med.lire_fichier(_sauvegarde(tmp_path, {"data/myelectricaldata.db": v2, "config/x/cache.db": v1}), AUJ).jours) == 730
    with pytest.raises(ValueError, match="Aucun jour"):
        import_med.lire_fichier(_sauvegarde(tmp_path, {"data/myelectricaldata.db": v2}), AUJ)


def test_sauvegardes_refusees(tmp_path):
    with pytest.raises(ValueError, match="Aucune base"):  # la base d'un autre add-on n'est pas prise
        import_med.lire_fichier(_sauvegarde(tmp_path, {"data/x": b"x"}), AUJ)
    with pytest.raises(ValueError, match="PostgreSQL"):
        import_med.lire_fichier(_sauvegarde(tmp_path, {"data/postgres/PG_VERSION": b"17"}, "7b720916_myelectricaldata_new"), AUJ)
    for contenu in (b"SecureTar\x02" + bytes(range(256)) * 9, bytes(range(256)) * 9, b""):
        with pytest.raises(ValueError, match="chiffrée"):
            import_med.lire_fichier(_tar(tmp_path / "c.tar", {"./backup.json": b"{}", "x_myelectricaldata.tar.gz": contenu}), AUJ)
    entiere = _sauvegarde(tmp_path, {"data/myelectricaldata.db": secrets.token_bytes(200000)}).read_bytes()
    (tmp_path / "coupee.tar").write_bytes(entiere[:len(entiere) // 2])
    with pytest.raises(ValueError, match="illisible"):
        import_med.lire_fichier(tmp_path / "coupee.tar", AUJ)
    with pytest.raises(ValueError, match="pas une base"):
        (tmp_path / "texte").write_bytes(b"bonjour")
        import_med.lire_fichier(tmp_path / "texte", AUJ)


def test_base_envoyee_par_la_page(tmp_path):
    """Envoi du fichier : lu, puis effacé, y compris quand il est refusé."""
    recus = []

    async def importer(source):
        recus.append((source, source.stat().st_size if isinstance(source, Path) else None))
        return {"jours_lus": len(import_med.lire_fichier(source, AUJ).jours)} if isinstance(source, Path) else {"texte": source}

    async def essai():
        s = svc.Service(Config(), FausseBase(), FauxHA())
        s.importer_med = importer
        async with TestClient(TestServer(application(s))) as c:
            async def envoyer(contenu):
                f = FormData()
                f.add_field("fichier", contenu, filename="cache.db")
                return await c.post("/api/import/med", data=f)
            bonne = _base_v1(tmp_path / "cache.db", {"00000000000001": 27150}).read_bytes()
            r = await envoyer(bonne)
            assert r.status == 200 and (await r.json())["jours_lus"] == 730
            r = await envoyer(b"rien" * 100)
            assert r.status == 400 and "pas une base" in await r.text()
            r = await c.post("/api/import/med", data="{}", headers={"Content-Type": "text/plain"})
            assert (await r.json())["texte"] == "{}"
            assert recus[0][1] == len(bonne)
            assert not any(p.exists() or p.parent.exists() for p, _ in recus if isinstance(p, Path))
    asyncio.run(essai())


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
            bilan = await s.bilan_med()
            assert bilan["du"] == date(2022, 12, 1) and bilan["annees"][2022] == 31 and sum(bilan["annees"].values()) == bilan["jours"]
            # Bilans et publication acceptent ces jours sans répartition
            await s.publier()
            assert (await s.jours_modele(date(2023, 6, 1), date(2023, 6, 1)))[date(2023, 6, 1)].total == 27.15
            # Un jour mesuré ensuite reprend la main
            await base.ajouter_releves("easf01", [], "x")
            # Une seule année retirée : les autres jours importés et les jours mesurés restent
            avant_retrait = {j["jour"] for j in await base.jours(*tout) if j["total_kwh"] is not None}
            await s.oublier_med(2022, attendre=True)
            reste = {j["jour"] for j in await base.jours(*tout) if j["total_kwh"] is not None}
            assert reste == {j for j in avant_retrait if j.year != 2022 or j in set(avant)}
            assert 2022 not in (await s.bilan_med())["annees"]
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


# Total d'un jour saisi à la main : journée d'installation du ZLinky, panne…
@pytest.mark.parametrize("option", ["BASE", "HC", "TEMPO"])
def test_total_corrige_puis_retire(dsn, monkeypatch, option):
    monkeypatch.setattr(svc, "aujourd_hui", lambda: AUJ)

    async def scenario():
        base, s = await _service(dsn, option)
        try:
            tous = [j for j in await base.jours(date(2020, 1, 1), AUJ - timedelta(days=1)) if j["total_kwh"] is not None]
            avant = tous[-1]
            jour = avant["jour"]
            lire = lambda: base.jours(jour, jour)  # noqa: E731
            await s.corriger_total(jour, 43.06)
            for _ in range(2):  # le recalcul périodique ne reprend pas la main
                [j] = await lire()
                assert (j["total_kwh"], j["complet"], j["source_total"]) == (43.06, True, "manuel")
                if option == "BASE":
                    assert (j["hc_kwh"], j["hp_kwh"], j["cout"], j["detail"]) == (0, 43.06, 8.612, {"BLEU": {"HP": 43.06}})
                else:
                    assert j["hc_kwh"] is j["hp_kwh"] is j["cout"] is j["detail"] is None
                await s.recalculer(jour - timedelta(days=2), AUJ)
            assert await base.totaux_manuels() == {jour: 43.06}
            await base.enregistrer_prix([LignePrix(date(2023, 1, 1), "BLEU", "HP", 0.3)])
            await s.recalculer_tout()
            [j] = await lire()
            assert j["total_kwh"] == 43.06 and j["cout"] == (12.918 if option == "BASE" else None)
            await base.enregistrer_prix([LignePrix(date(2023, 1, 1), "BLEU", "HP", 0.2)])
            await s.corriger_total(jour, None)
            [j] = await lire()
            assert {k: v for k, v in j.items() if k != "maj"} == {k: v for k, v in avant.items() if k != "maj"}
            for jour_, kwh in ((AUJ, 5), (jour, 0), (jour, 5000), (jour, float("nan")), (jour, None)):
                with pytest.raises(ValueError):
                    await s.corriger_total(jour_, kwh)
        finally:
            await base.fermer()

    asyncio.run(scenario())
