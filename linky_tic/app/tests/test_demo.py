"""Mode démo : calendrier Tempo et données fictives crédibles, base remplie sans Home Assistant."""

import asyncio
from datetime import UTC, date, datetime, timedelta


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


def test_appareils_de_la_demo():
    """La page Appareils de bout en bout : liste, journée, période refusée, Home Assistant injoignable."""
    from aiohttp.test_utils import TestClient, TestServer

    from linky_tic.ha import ErreurHA
    from linky_tic.web import application

    async def scenario():
        ha = demo.HADemo(demo.calendrier_tempo(date(2024, 1, 1), date(2030, 1, 1)))
        s = svc.Service(demo.config_demo(Config()), FausseBase(), ha)
        await ha.connecter()
        await demo.preparer(s, jours=20)
        async with TestClient(TestServer(application(s))) as c:
            hier = svc.aujourd_hui() - timedelta(days=1)
            r = await (await c.get(f"/api/appareils?debut={hier - timedelta(days=6)}&fin={hier}")).json()
            j = await (await c.get(f"/api/appareils/journee?id=sensor.demo_cumulus_energy&jour={hier}")).json()
            led = f"/api/appareils/journee?id=sensor.demo_eclairage_energy&jour={hier}"
            estimes = [(await (await c.get(led + x)).json())["total"]["total_kwh"] for x in ("", "&estime=1")]
            refus = [(await c.get(u)).status for u in ("/api/appareils?debut=2020-01-01&fin=2026-01-01", "/api/appareils/journee?id=x")]

            async def muet():
                raise ErreurHA("Non connecté à Home Assistant")
            ha.appareils = muet
            refus.append((await c.get("/api/appareils")).status)
            s.cfg.page_appareils = False  # option coupée : page masquée, plus aucune lecture
            refus.append((await c.get("/api/appareils")).status)
            assert (await (await c.get("/api/etat")).json())["page_appareils"] is False
            return r, j, refus, estimes
    r, j, refus, estimes = asyncio.run(scenario())
    assert refus == [400, 404, 503, 404]
    cumulus = next(a for a in r["appareils"] if a["nom"] == "Cumulus")
    assert len(cumulus["jours"]) == 7 and cumulus["hp_kwh"] == 0 and cumulus["total_kwh"] > 10 and r["offre"] == "TEMPO"
    assert cumulus["cout"] == cumulus["hc_cout"] > 0 and cumulus["hp_cout"] == 0
    for a in r["appareils"]:  # les six prix Tempo redonnent les totaux
        for k in ("hc_kwh", "hc_cout", "hp_kwh", "hp_cout"):
            assert abs(sum(c[k] for c in a["couleurs"].values()) - a[k]) < 0.002
    assert len(j["heures"]) in (23, 24, 25) and abs(sum(h["total_kwh"] for h in j["heures"]) - j["total"]["total_kwh"]) < 0.01
    par_nom = {a["nom"]: a for a in r["appareils"]}
    led, repos = par_nom["Éclairage miroir"], par_nom["Ventilateur"]
    assert led["estime"] and led["total_kwh"] == round(7 * 5 * 0.004, 3) and led["cout"] > 0  # 4 W, 5 h par soir
    assert estimes == [0, 0.02]  # la journée n'est estimée que si la période l'est
    assert not repos["estime"] and repos["total_kwh"] == 0 and repos["joignable"] and repos["allume"] is False
    assert not cumulus["estime"]


def test_compteur_des_appareils(monkeypatch):
    """Départ choisi, remise à zéro à la main, annulation, anniversaire et date prévue ; Home Assistant muet : rien ne bouge."""
    from datetime import UTC, datetime

    from aiohttp.test_utils import TestClient, TestServer

    from linky_tic.ha import ErreurHA
    from linky_tic.tarifs import PARIS
    from linky_tic.web import application

    vrai = svc.maintenant()
    heure = [vrai.astimezone(PARIS).replace(hour=12, minute=20, second=0, microsecond=0) - timedelta(days=1)]
    monkeypatch.setattr(svc, "maintenant", lambda: heure[0].astimezone(UTC))
    monkeypatch.setattr(svc, "aujourd_hui", lambda: heure[0].astimezone(PARIS).date())

    async def scenario():
        ha = demo.HADemo(demo.calendrier_tempo(date(2024, 1, 1), date(2030, 1, 1)))
        s = svc.Service(demo.config_demo(Config()), FausseBase(), ha)
        await ha.connecter()
        await demo.preparer(s, jours=20)
        url = "/api/appareils/compteur"
        lire = ha.consommations

        async def jusqu_a_maintenant(ids, a, b):  # la démo suit la vraie horloge, pas celle du test
            return await lire(ids, a, min(b, heure[0].replace(minute=0)))
        ha.consommations = jusqu_a_maintenant

        def cumulus(r):
            return next(a for a in r["appareils"] if a["nom"] == "Cumulus")["total_kwh"]
        async with TestClient(TestServer(application(s))) as c:
            async def regler(**d):
                r = await c.post(url, json=d)
                return await r.json() if r.status == 200 else r.status
            assert await (await c.get(url)).json() == {"compteur": None}
            auj = svc.aujourd_hui()
            depart = auj - timedelta(days=5)
            r = await regler(action="regler", depuis=depart.isoformat(), annuel="")
            total = cumulus(r)
            assert total > 5 and r["compteur"]["prochaine"] is None and r["debut"] == depart.isoformat()
            assert s.base.etat["appareils_en_cours"]["appareils"]  # la sauvegarde SQL contient la période en cours
            r = await regler(action="zero")
            bilan = r["compteur"]["periodes"][0]
            assert cumulus(r) == 0 and cumulus(bilan) == total and not bilan["auto"]
            assert datetime.fromisoformat(r["compteur"]["depuis"]) == heure[0].replace(minute=0)
            assert await regler(action="zero") == 400  # deux clics de suite
            r = await regler(action="annuler")
            assert cumulus(r) == total and r["compteur"]["periodes"] == [] and await regler(action="annuler") == 400
            for faux in ({"action": "regler", "depuis": ""}, {"action": "regler", "depuis": "2001-01-01"}, {"action": "x"},
                         {"action": "regler", "depuis": depart.isoformat(), "annuel": "32/1"}):
                assert await regler(**faux) == 400
            # Période libre : sa propre remise à zéro, sans toucher aux deux autres
            avant, vraie = s.base.etat["appareils_compteur"], heure[0]
            heure[0] -= timedelta(days=1)  # la démo n'a pas de données après maintenant
            assert await (await c.get(url + "?quel=libre")).json() == {"compteur": None}
            assert await regler(quel="libre", action="annuler") == 400 and await regler(quel="annee", action="zero") == 400
            assert await regler(quel="libre", action="regler", depuis=depart.isoformat()) == 400
            r = await regler(quel="libre", action="zero")
            debut = heure[0].replace(minute=0)
            assert datetime.fromisoformat(r["compteur"]["depuis"]) == debut and cumulus(r) == 0 and r["compteur"]["periodes"] == []
            heure[0] = vraie
            r = await regler(quel="libre", action="zero")
            assert len(r["compteur"]["periodes"]) == 1 and cumulus(r["compteur"]["periodes"][0]) > 0
            r = await regler(quel="libre", action="annuler")
            assert datetime.fromisoformat(r["compteur"]["depuis"]) == debut and cumulus(r) > 0
            assert await regler(quel="libre", action="annuler") == {"compteur": None}  # retour aux dates
            assert s.base.etat["appareils_compteur"] == avant and not s.base.etat.get("appareils_annee")
            # Anniversaire demain : la remise à zéro attend minuit et quart, et ne se fait qu'une fois
            demain = auj + timedelta(days=1)
            r = await regler(action="regler", depuis=depart.isoformat(), annuel=f"{demain.day}/{demain.month}")
            assert r["compteur"]["periodes"] == [] and r["compteur"]["prochaine"]
            heure[0] = datetime(demain.year, demain.month, demain.day, 0, 5, tzinfo=PARIS)
            assert (await (await c.get(url)).json())["compteur"]["periodes"] == []
            heure[0] += timedelta(minutes=15)
            vrais = ha.appareils

            async def muet():
                raise ErreurHA("Non connecté")
            ha.appareils = muet
            assert (await c.get(url)).status == 503 and not s.base.etat["appareils_compteur"].get("periodes")
            ha.appareils = vrais
            for _ in range(2):
                r = await (await c.get(url)).json()
                assert len(r["compteur"]["periodes"]) == 1 and r["compteur"]["periodes"][0]["auto"] and r["debut"] == demain.isoformat()
            assert await regler(action="annuler") == 400  # une remise à zéro automatique ne s'annule pas
            prevue = (demain + timedelta(days=9)).isoformat()
            r = await regler(action="regler", depuis=prevue, annuel="")
            assert r["compteur"]["prevue"] == prevue and r["debut"] == demain.isoformat()
            # Année civile : rien à régler, indépendante du contrat, remise à zéro le 1er janvier
            assert (await c.get(url + "?quel=x")).status == 400
            r = await (await c.get(url + "?quel=annee")).json()
            an = demain.year
            assert r["debut"] == f"{an}-01-01" and r["compteur"]["periodes"] == []
            if depart.year == an:  # les tout premiers jours de janvier, l'année compte moins que les 5 derniers jours
                assert cumulus(r) >= total
            assert datetime.fromisoformat(r["compteur"]["prochaine"]) == datetime(an + 1, 1, 1, tzinfo=PARIS)
            avant = s.base.etat["appareils_compteur"]
            heure[0] = datetime(an + 1, 1, 1, 0, 20, tzinfo=PARIS)
            r = await (await c.get(url + "?quel=annee")).json()
            assert r["debut"] == f"{an + 1}-01-01" and len(r["compteur"]["periodes"]) == 1 and cumulus(r) == 0
            assert s.base.etat["appareils_compteur"] == avant and s.base.etat["appareils_en_cours_annee"]
    asyncio.run(scenario())
