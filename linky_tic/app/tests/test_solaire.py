"""Autoconsommation solaire : production lue dans Home Assistant, export du Linky, taux et économie."""
import asyncio
import json
from datetime import UTC, date, datetime, time, timedelta

import pytest

from linky_tic import service as svc
from linky_tic import solaire as sol
from linky_tic.config import Config, charger
from linky_tic.ha import ClientHA, ErreurHA
from linky_tic.prix import Grille, LignePrix

from .outils import paris
from .test_service import FausseBase, FauxHA

BASE = Grille([LignePrix(date(2020, 1, 1), "BLEU", "HP", 0.20), LignePrix(date(2020, 1, 1), "BLEU", "HC", 0.10)])


def h(jour: int, heure: int) -> datetime:
    return paris(2026, 6, jour, heure).astimezone(UTC)


def test_option_du_compteur_des_panneaux(tmp_path, monkeypatch):
    f = tmp_path / "options.json"
    monkeypatch.setenv("LINKY_TIC_OPTIONS", str(f))
    for saisie, attendu in ((None, []), ("", []), ("sensor.pv", ["sensor.pv"]), (" sensor.a, sensor.b ", ["sensor.a", "sensor.b"])):
        f.write_text(json.dumps({"entite_production": saisie}), encoding="utf-8")
        cfg = charger()
        assert cfg.production == attendu
        assert not set(attendu) & set(cfg.grandeur_de())  # pas un index du Linky : rien n'est enregistré en base


def test_prix_de_l_heure_selon_l_option():
    plages = [(time(12, 30), time(14, 30))]
    prix = sol.prix_heure("HC", BASE, {}, plages)
    assert [prix(h(2, k)) for k in (11, 12, 13)] == [pytest.approx(v) for v in (0.20, 0.15, 0.10)]  # 12 h : moitié HC
    assert sol.prix_heure("BASE", BASE, {}, plages)(h(2, 13)) == pytest.approx(0.20)
    tempo = Grille([LignePrix(date(2020, 1, 1), "ROUGE", "HP", 0.70), LignePrix(date(2020, 1, 1), "ROUGE", "HC", 0.15)])
    prix = sol.prix_heure("TEMPO", tempo, {date(2026, 6, 2): "ROUGE"}, [])
    assert prix(h(2, 13)) == pytest.approx(0.70) and prix(h(3, 5)) == pytest.approx(0.15)  # avant 6 h : jour Tempo de la veille
    assert prix(h(3, 13)) is None  # couleur inconnue


def test_autoconsommation_et_economie_d_un_jour():
    prix = sol.prix_heure("HC", BASE, {}, [(time(13), time(14))])
    d = date(2026, 6, 2)
    j = sol.par_jour([(h(2, 12), 2.0), (h(2, 13), 3.0)], {d: 1.0}, {h(2, 13): 1.0}, {d: 6.0}, prix)[d]
    assert (j["produit"], j["exporte"], j["auto"], j["reseau"]) == (5.0, 1.0, 4.0, 6.0)
    assert j["euros"] == pytest.approx(2 * 0.20 + 2 * 0.10)  # 2 kWh gardés en heures pleines, 2 en heures creuses
    c = sol.cumul([j])
    assert (c["taux_auto"], c["part_besoins"]) == (80.0, 40.0)


def test_export_connu_au_jour_seulement_et_export_superieur():
    prix, d = sol.prix_heure("BASE", BASE, {}, []), date(2026, 6, 2)
    # Export importé du site Enedis : une valeur par jour, sans les heures
    assert sol.par_jour([(h(2, 12), 5.0)], {d: 1.0}, {}, {}, prix)[d]["euros"] == pytest.approx(0.80)
    # L'export dépasse la production (relevés décalés) : jamais d'autoconsommation négative
    j = sol.par_jour([(h(2, 12), 1.0)], {d: 1.2}, {}, {}, prix)[d]
    assert (j["auto"], j["euros"]) == (0.0, 0.0)


def test_jours_sans_export_hors_des_taux():
    prix = sol.prix_heure("BASE", BASE, {}, [])
    jours = sol.par_jour([(h(1, 12), 10.0), (h(2, 12), 5.0)], {date(2026, 6, 2): 1.0}, {}, {date(2026, 6, 1): 3.0, date(2026, 6, 2): None}, prix)
    c = sol.bilan(jours, date(2026, 6, 2))["resume"]["mois"]
    assert c["produit"] == 15.0 and c["exporte"] == 1.0 and c["taux_auto"] == 80.0
    assert c["part_besoins"] is None and c["jours_sans_export"] == 1  # aucun jour avec export et soutirage connus
    vide = sol.bilan({}, date(2026, 6, 2))["resume"]["annee"]
    assert vide["produit"] is None and vide["taux_auto"] is None and vide["euros"] is None


def test_lecture_dans_home_assistant():
    ha, demandes = ClientHA("", "", ""), []

    async def commande(type_, delai=300, **d):
        demandes.append((type_, d.get("period")))
        if type_ == "energy/get_prefs":
            return {"energy_sources": [{"type": "grid"}, {"type": "solar", "stat_energy_from": "sensor.pv"}]}
        t = datetime.fromisoformat(d["start_time"]).timestamp() * 1000
        if d["period"] == "5minute":
            return {"sensor.pv": [{"start": t, "change": 0.1}, {"start": t + 300_000, "change": 0.2}, {"start": t + 3_600_000, "change": 0.4}]}
        return {"sensor.pv": [{"start": t, "change": 1.5}, {"start": t + 3_600_000, "change": None}]}

    ha.commande = commande
    t = datetime(2026, 6, 2, 12, 34, tzinfo=UTC)
    assert asyncio.run(ha.panneaux()) == ["sensor.pv"]
    assert asyncio.run(ha.consommations(["sensor.pv"], t - timedelta(days=40), t))["sensor.pv"] == [
        (t - timedelta(days=40), 1.5), (t - timedelta(days=9), 1.5)]  # deux lectures : un mois à la fois
    r = asyncio.run(ha.heure_entamee(["sensor.pv"], t))["sensor.pv"]
    assert r == [(datetime(2026, 6, 2, 11, tzinfo=UTC), pytest.approx(0.3)), (datetime(2026, 6, 2, 12, tzinfo=UTC), pytest.approx(0.4))]

    async def sans_tableau(type_, **d):
        raise ErreurHA("{'code': 'not_found', 'message': 'No prefs'}")

    ha.commande = sans_tableau
    assert asyncio.run(ha.panneaux()) == []


@pytest.fixture
def scene(monkeypatch):
    """Deux jours de juin : 2 kWh injectés le 2, rien le 3 (l'index n'a pas bougé, donc aucun relevé)."""
    monkeypatch.setattr(svc, "aujourd_hui", lambda: date(2026, 6, 3))
    monkeypatch.setattr(svc, "maintenant", lambda: h(3, 14) + timedelta(minutes=20))
    base, ha = FausseBase(), FauxHA()
    base.prix = {(date(2020, 1, 1), "BLEU", "HP"): 0.20}
    base.j = {date(2026, 6, k): {"jour": date(2026, 6, k), "total_kwh": 4.0} for k in (1, 2, 3)}

    async def journaliers(g):
        return [(date(2026, 6, 1), 100.0), (date(2026, 6, 2), 102.0)] if g == "eait" else []

    async def horaires(g):
        return [(h(1, 12), 100.0), (h(2, 12), 102.0)]

    base.maxima_journaliers, base.maxima_horaires = journaliers, horaires
    ha.lectures = []

    async def consommations(ids, a, b):
        ha.lectures.append((ids, a))
        return {i: [(t, 8.0) for t in (h(2, 12), h(3, 12)) if a <= t < b] for i in ids}

    async def heure_entamee(ids, t):
        return {i: [(h(3, 12), 99.0), (h(3, 14), 0.5)] for i in ids}  # 12 h : déjà dans les statistiques horaires

    async def panneaux():
        return []

    ha.consommations, ha.heure_entamee, ha.panneaux = consommations, heure_entamee, panneaux
    return svc.Service(Config(production=["sensor.pv"], option_tarifaire="BASE"), base, ha), ha


def test_service_autoconsommation(scene):
    s, ha = scene

    async def scenario():
        so = (await s.production())["solaire"]
        r = so["resume"]
        assert (r["hier"]["produit"], r["hier"]["exporte"], r["hier"]["auto"]) == (8.0, 2.0, 6.0)
        assert r["hier"]["euros"] == 1.2 and r["hier"]["part_besoins"] == 60.0
        # Aujourd'hui : heure entamée comprise ; l'index d'injection n'a pas bougé, donc aucun export
        assert (r["aujourdhui"]["produit"], r["aujourdhui"]["exporte"], r["aujourdhui"]["taux_auto"]) == (8.5, 0.0, 100.0)
        # Lecture suivante : la dernière journée seulement, sans rien compter deux fois
        assert (await s.production(timedelta(0)))["solaire"]["resume"]["mois"]["produit"] == 16.5
        assert ha.lectures[1][1] == h(2, 14) and ha.lectures[0][1] < h(1, 0)

    asyncio.run(scenario())


def test_home_assistant_muet_puis_sans_panneaux(scene):
    s, ha = scene

    async def scenario():
        await s.production()

        async def panne(*a):
            raise TimeoutError

        ha.consommations = panne
        for _ in range(2):  # dernières valeurs gardées, un seul avertissement
            assert (await s.production(timedelta(0)))["solaire"]["resume"]["hier"]["produit"] == 8.0
        assert sum("solaire" in l["message"] for l in s.journal) == 1
        s.cfg.production = []
        p = await s.production(timedelta(0))
        assert p["solaire"] is None and p["disponible"] and p["resume"]["hier"]["kwh"] == 2.0  # page Production d'avant

    asyncio.run(scenario())


def test_page_ouverte_avant_la_connexion(scene, monkeypatch):
    """L'absence de panneaux lue avant la connexion à Home Assistant ne reste pas affichée plusieurs minutes."""
    s, ha = scene
    minute = [20.0]
    monkeypatch.setattr(svc, "maintenant", lambda: h(3, 14) + timedelta(minutes=minute[0]))

    async def scenario():
        ha.connecte.clear()
        p = await s.production()
        assert p["solaire"] is None and p["panneaux"] == "attente" and p["disponible"]
        ha.connecte.set()
        lire = ha.consommations

        async def panne(*a):
            raise TimeoutError

        ha.consommations = panne
        minute[0] += 0.25
        assert (await s.production())["panneaux"] == "erreur"
        ha.consommations = lire
        assert (await s.production())["panneaux"] == "erreur"  # pas une lecture à chaque appel
        minute[0] += 0.25
        p = await s.production()
        assert p["panneaux"] == "lus" and p["solaire"]["resume"]["hier"]["produit"] == 8.0
        s.cfg.production = []
        assert (await s.production(timedelta(0)))["panneaux"] == "aucun"

    asyncio.run(scenario())


def test_compteur_sans_statistiques_et_sans_export(scene):
    s, ha = scene

    async def scenario():
        async def rien(*a):
            return {}

        async def aucun(g):
            return []

        lire, entamee = ha.consommations, ha.heure_entamee
        ha.consommations = ha.heure_entamee = rien
        assert (await s.production())["solaire"] == {"compteurs": ["sensor.pv"], "vide": True}
        ha.consommations, ha.heure_entamee, s.base.maxima_journaliers = lire, entamee, aucun
        s._panneaux = ([], None, {})
        p = await s.production(timedelta(0))
        assert p["disponible"] and "resume" not in p and p["solaire"]["export_connu"] is False
        assert p["solaire"]["resume"]["hier"]["auto"] is None and p["solaire"]["resume"]["hier"]["produit"] == 8.0
        assert "production" not in await s.contenu_mqtt()  # l'export MQTT ne publie que l'injection relevée

    asyncio.run(scenario())


def test_appareil_alimente_par_le_soleil(scene):
    """2 kWh d'un cumulus à midi, 0,2 kWh pris au réseau : le soleil fournit le reste, l'heure n'est pas un faux saut."""
    s, ha = scene

    async def scenario():
        async def appareils():
            return [{"id": "sensor.cumulus", "nom": "Cumulus"}]

        async def courbe(*a):
            return [{"debut": h(2, k) + timedelta(minutes=m), "kwh": 0.1} for k in (12, 20) for m in (0, 30)]

        async def consommations(ids, a, b):
            pas = [(h(2, 12), 8.0)] if ids == ["sensor.pv"] else [(h(2, 12), 2.0), (h(2, 20), 2.0)]
            return {i: pas for i in ids}

        ha.appareils, ha.consommations, s.base.courbe = appareils, consommations, courbe
        jour = date(2026, 6, 2)
        a = (await s.appareils(jour, jour))["appareils"][0]
        assert (a["total_kwh"], a["ecarte_kwh"]) == (2.0, 2.0)  # le soir, sans soleil, 2 kWh restent impossibles

        async def panne():
            raise TimeoutError

        s.cfg.production, ha.panneaux = [], panne  # panneaux illisibles : la page Appareils s'affiche quand même
        assert (await s.appareils(jour, jour))["appareils"][0]["total_kwh"] == 2.0

    asyncio.run(scenario())


def test_bilan_par_annee_civile():
    un = {"produit": 2.0, "exporte": 0.5, "auto": 1.5, "reseau": 4.0, "euros": 0.3}
    jours = {date(2025, 1, 1) + timedelta(days=i): un for i in range(375)}  # jusqu'au 10 janvier 2026
    a, b = sol.bilan(jours, date(2026, 1, 10))["annees"]
    assert (a["annee"], a["produit"], a["avant"], a["reseau"]) == (2025, 730.0, None, 1460.0)
    assert (b["annee"], b["produit"], b["avant"], b["fin"]) == (2026, 20.0, 20.0, date(2026, 1, 10))
    # première année entamée en cours de route : pas de comparaison trompeuse
    assert sol.bilan({j: x for j, x in jours.items() if j > date(2025, 1, 5)}, date(2026, 1, 10))["annees"][1]["avant"] is None


def test_compteur_qui_chute_puis_revient():
    t = [datetime(2026, 6, 1, 8 + i, tzinfo=UTC) for i in range(8)]
    # chute puis retour l'heure suivante : seule la vraie production compte
    assert sol.production_reelle(dict(zip(t, [1.0, -100.0, 101.0, 2.0]))) == ({t[0]: 1.0, t[2]: 1.0, t[3]: 2.0}, {})
    # remise à zéro : le compteur repart de rien, sa production compte en entier
    assert sum(sol.production_reelle(dict(zip(t, [1.0, -100.0, 1.0, 2.0])))[0].values()) == 4.0
    # retour trop tardif pour être celui de la chute
    assert sum(sol.production_reelle({t[0]: -1.0, t[5]: 2.0})[0].values()) == 2.0


def test_total_du_compteur_compte_comme_production():
    t = [datetime(2026, 6, 1, 8 + i, tzinfo=UTC) for i in range(8)]
    # cumul « total en augmentation » passé par zéro : ses 5 452 kWh reviennent en une heure
    assert sol.production_reelle(dict(zip(t, [1.0, 5452.0, 2.0]))) == ({t[0]: 1.0, t[2]: 2.0}, {t[1]: 5452.0})
    # trois jours sans relevé : l'énergie de la coupure arrive d'un coup et compte
    apres = t[0] + timedelta(days=3)
    assert sol.production_reelle({t[0]: 1.0, apres: 60.0}) == ({t[0]: 1.0, apres: 60.0}, {})


def test_saut_ecarte_et_signale_une_fois(scene):
    s, ha = scene

    async def essai():
        lire = ha.consommations

        async def saut(ids, a, b):
            return {i: l + ([(h(3, 13), 5452.0)] if a <= h(3, 13) < b else []) for i, l in (await lire(ids, a, b)).items()}
        ha.consommations = saut
        for _ in range(2):
            _, heures = await s._production_solaire()
        assert h(3, 13) not in heures and heures[h(3, 12)] == 8.0
        assert len([1 for l in s.journal if "5452 kWh" in l["message"]]) == 1
    asyncio.run(essai())
