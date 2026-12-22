"""Exports InfluxDB / VictoriaMetrics : line protocol, requêtes, export complet vers un faux serveur."""

import asyncio
from collections import Counter
from datetime import UTC, date, datetime, timedelta

import aiohttp
import pytest
from aiohttp import web

from linky_tic import exports as exp
from linky_tic import service as svc
from linky_tic.config import Config

from .test_service import FausseBase, FauxHA


def test_ligne_et_echappement():
    t = datetime(2026, 12, 7, 23, 0, tzinfo=UTC)
    l = exp.ligne("linky_tic_jour", {"prm": "212", "couleur": "BLEU", "note": "a b,c=d", "vide": None},
                  {"total_kwh": 11.077, "complet": True, "absent": None, "nan": float("nan")}, t)
    assert l == r"linky_tic_jour,couleur=BLEU,note=a\ b\,c\=d,prm=212 total_kwh=11.077,complet=true 1796684400"
    assert exp.ligne("m", {}, {"x": None}, t) is None


def test_lignes_des_donnees():
    jours = [{"jour": date(2026, 12, 7), "total_kwh": 11.077, "hc_kwh": 5.5, "hp_kwh": 5.57, "cout": 4.83, "couleur": "ROUGE",
              "detail": {"ROUGE": {"HP": 5.574, "HC": 0.696}}, "pmax_va": 2540.0, "complet": True},
             {"jour": date(2026, 12, 8), "total_kwh": None, "pmax_va": None}]
    l = exp.lignes_jours(jours, "212")
    assert len(l) == 1 and "rouge_hp_kwh=5.574" in l[0] and l[0].endswith(" 1796598000")  # 7/12 à minuit, heure de Paris
    h = exp.lignes_heures([{"debut": datetime(2026, 12, 7, 18, tzinfo=UTC), "couleur": "ROUGE", "tarif": "HP", "kwh": 0.9, "cout": 0.66}], "212")
    assert h == ["linky_tic_heure,couleur=ROUGE,prm=212,tarif=HP kwh=0.9,cout=0.66 1796666400"]
    c = exp.lignes_courbe([{"debut": datetime(2026, 12, 7, 18, tzinfo=UTC), "kwh": 0.5, "w_ccasn": None, "tarif": "HP", "couleur": "ROUGE", "cout": None}], "212")
    assert "puissance_w=1000.0,kwh=0.5" in c[0]


def test_configuration_et_requetes():
    v1 = exp.ConfigExport.depuis("influxdb", {"url": "http://h:8086/", "base": "maison", "utilisateur": "u", "mot_de_passe": "p", "intervalle": 5})
    assert v1.url == "http://h:8086" and v1.intervalle == 15 and v1.erreurs() == []
    url, params, ent = exp.requete_ecriture(v1)
    assert url == "http://h:8086/write" and params["db"] == "maison" and ent["Authorization"] == "Basic dTpw"
    assert v1.public()["mot_de_passe_defini"] and "mot_de_passe" not in v1.public()
    v2 = exp.ConfigExport.depuis("influxdb", {"url": "http://h:8086", "version": "2.x", "organisation": "o", "bucket": "b", "jeton": "T"})
    url, params, ent = exp.requete_ecriture(v2)
    assert url == "http://h:8086/api/v2/write" and params == {"org": "o", "bucket": "b", "precision": "s"} and ent["Authorization"] == "Token T"
    assert exp.ConfigExport.depuis("influxdb", {"url": "h", "version": "2.x"}).erreurs()
    vm = exp.ConfigExport.depuis("victoriametrics", {"url": "http://h:8428", "base": "linky"})
    url, params, ent = exp.requete_ecriture(vm)
    assert url == "http://h:8428/write" and params["db"] == "linky" and "Authorization" not in ent


async def _avec_serveur(scenario):
    """Faux serveur InfluxDB / VictoriaMetrics : garde toutes les requêtes reçues."""
    srv = {"requetes": [], "effacements": [], "statut": 204, "statut_effacer": 204}

    async def ecrire(req: web.Request) -> web.Response:
        corps = await req.text()
        srv["requetes"].append((req.path, dict(req.query), req.headers.get("Authorization", ""), corps))
        return web.Response(status=srv["statut"])

    async def noms(req: web.Request) -> web.Response:
        return web.json_response({"data": ["linky_tic_jour_total_kwh", "autre_metrique"]})

    async def effacer(req: web.Request) -> web.Response:
        srv["effacements"].append(req.query["match[]"])
        return web.Response(status=srv["statut_effacer"])

    app = web.Application()
    app.router.add_post("/write", ecrire)
    app.router.add_get("/api/v1/label/__name__/values", noms)
    app.router.add_post("/api/v1/admin/tsdb/delete_series", effacer)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()
    srv["url"] = f"http://127.0.0.1:{site._server.sockets[0].getsockname()[1]}"
    try:
        return await scenario(srv)
    finally:
        await runner.cleanup()


def test_export_complet_vers_un_faux_serveur(monkeypatch):
    monkeypatch.setattr(svc, "aujourd_hui", lambda: date(2026, 12, 8))

    async def scenario(srv):
        s = svc.Service(Config(), FausseBase(), FauxHA())
        await s.demarrer()
        config = {"url": srv["url"], "base": "linky", "actif": True, "utilisateur": "Marlboro62"}
        await s.enregistrer_config_export("influxdb", {**config, "mot_de_passe": "secret"})
        # un mot de passe vide dans le formulaire garde celui enregistré
        await s.enregistrer_config_export("influxdb", {**config, "mot_de_passe": ""})
        premier = await s.exporter("influxdb")
        second = await s.exporter("influxdb")
        await s.enregistrer_config_export("victoriametrics", config)
        async with aiohttp.ClientSession() as session:
            m = await exp.metriques(session, await s.config_export("victoriametrics"))
        return premier, second, m, srv["requetes"]

    premier, second, m, recu = asyncio.run(_avec_serveur(scenario))
    assert premier["resultat"] == "ok" and premier["depuis"] == "2026-11-02" and premier["lignes"] > 30
    assert second["depuis"] == "2026-12-05" and second["lignes"] < premier["lignes"]  # ensuite, 3 derniers jours
    chemin, params, auth, corps = recu[0]
    assert chemin == "/write" and params["db"] == "linky" and auth.startswith("Basic ")
    assert "linky_tic_jour,couleur=ROUGE,prm=12345678901234" in corps
    assert m == ["linky_tic_jour_total_kwh"]


def test_victoriametrics_recoit_chaque_point_une_seule_fois(monkeypatch):
    monkeypatch.setattr(svc, "aujourd_hui", lambda: date(2026, 12, 8))

    async def scenario(srv):
        s = svc.Service(Config(), FausseBase(), FauxHA())
        await s.demarrer()
        heure = [max(max(s.base.r[g]) for g in s.correspondance if s.base.r.get(g))]
        monkeypatch.setattr(svc, "maintenant", lambda: heure[0])
        await s.enregistrer_config_export("victoriametrics", {"url": srv["url"], "base": "linky", "actif": True})

        def recues():
            return [l for r in srv["requetes"] for l in r[3].splitlines()]

        def cles():  # série (mesure et tags) et horodatage
            return Counter((l.split()[0], l.split()[-1]) for l in recues())
        premier = await s.exporter("victoriametrics")
        assert premier["resultat"] == "ok" and premier["depuis"] == "2026-11-02" and premier["lignes"] > 30
        assert max(cles().values()) == 1
        assert not any(l.startswith("linky_tic_jour") and l.endswith(f" {int(exp.jour_depuis(date(2026, 12, 8)).timestamp())}")
                       for l in recues())  # la journée en cours n'est pas terminée
        assert (await s.exporter("victoriametrics"))["lignes"] == 0

        # Le temps passe sans relevé (Home Assistant arrêté) : rien ne part ; après un relevé, seulement la suite
        heure[0] += timedelta(hours=3)
        assert (await s.exporter("victoriametrics"))["lignes"] == 0
        cle = next(iter(s.correspondance))
        dernier = await s.base.dernier_releve(cle)
        await s.base.ajouter_releves(cle, [(heure[0], dernier[1] + 1.5)], "temps_reel")
        await s.recalculer(date(2026, 12, 6), date(2026, 12, 8))
        r = await asyncio.gather(s.exporter("victoriametrics"), s.exporter("victoriametrics"))
        assert [x["resultat"] for x in r] == ["ok", "ok"] and max(cles().values()) == 1

        # Serveur en panne : les points partent au passage suivant
        avant = s.base.etat["exports_etat"]["victoriametrics"]["jusqua"]
        s.base.etat["exports_etat"]["victoriametrics"]["jusqua"] = {k: "2026-12-06T12:00:00+01:00" for k in avant}
        srv["statut"] = 500
        assert (await s.exporter("victoriametrics"))["resultat"].startswith("échec")
        srv["statut"] = 204
        assert (await s.exporter("victoriametrics"))["lignes"] > 0

        # Tout renvoyer : les séries de ce compteur sont effacées d'abord ; effacement refusé, rien n'est renvoyé
        srv["requetes"].clear()
        srv["statut_effacer"] = 403
        assert "effacement refusé" in (await s.exporter("victoriametrics", complet=True))["resultat"] and not srv["requetes"]
        srv["statut_effacer"] = 204
        tout = await s.exporter("victoriametrics", complet=True)
        assert tout["resultat"] == "ok" and tout["lignes"] >= premier["lignes"] and max(cles().values()) == 1
        assert srv["effacements"][-1] == ('{__name__=~"linky_tic_(jour|heure|courbe)_.+",db="linky",prm=~"|12345678901234"}')

        # Autre base : elle reçoit tout l'historique
        await s.enregistrer_config_export("victoriametrics", {"url": srv["url"], "base": "autre", "actif": True})
        assert (await s.exporter("victoriametrics"))["lignes"] == tout["lignes"]

        # Mise à jour depuis une version qui renvoyait 3 jours : seulement la suite du dernier envoi
        s.base.etat["exports_etat"] = {"victoriametrics": {"dernier": heure[0].isoformat(), "resultat": "ok", "historique_envoye": True}}
        assert (await s.exporter("victoriametrics"))["lignes"] == 0

    asyncio.run(_avec_serveur(scenario))


def test_echec_d_export_enregistre(monkeypatch):
    monkeypatch.setattr(svc, "aujourd_hui", lambda: date(2026, 12, 8))

    async def scenario():
        s = svc.Service(Config(), FausseBase(), FauxHA())
        await s.demarrer()  # des données à envoyer, vers un port fermé
        await s.enregistrer_config_export("influxdb", {"url": "http://127.0.0.1:9", "base": "x", "actif": True})
        return await s.exporter("influxdb")

    e = asyncio.run(scenario())
    assert e["resultat"].startswith("échec") and not e.get("historique_envoye")  # l'historique sera renvoyé


def test_numero_du_compteur_connu_avant_d_exporter(monkeypatch):
    """Entité du PRM indisponible au démarrage : le dernier numéro lu sert, rien ne part sans numéro."""
    monkeypatch.setattr(svc, "aujourd_hui", lambda: date(2026, 12, 8))

    class SansPrm(FauxHA):
        async def etats(self):
            return [{**e, "state": "unavailable"} if e["entity_id"] == Config().entite("prm") else e for e in await super().etats()]

    async def scenario(srv):
        base = FausseBase()
        config = {"url": srv["url"], "base": "linky", "actif": True}
        s = svc.Service(Config(), base, FauxHA())
        for t in exp.TYPES_EXPORT:
            await s.enregistrer_config_export(t, config)
            with pytest.raises(ValueError, match="pas encore lu"):  # Home Assistant arrêté
                await s.exporter(t)
        await s.demarrer()
        assert (await s.exporter("victoriametrics"))["lignes"] > 30 and base.etat["prm_connu"] == "12345678901234"

        s = svc.Service(Config(), base, SansPrm())  # redémarrage, entité indisponible
        await s.demarrer()
        assert s.prm == "12345678901234" and (await s.exporter("victoriametrics"))["lignes"] == 0
        assert all("prm=12345678901234" in l for r in srv["requetes"] for l in r[3].splitlines())

        s = svc.Service(Config(), FausseBase(), SansPrm())  # première installation : lu dès qu'il arrive
        await s.demarrer()
        assert s.prm is None
        await s.sur_changement({"data": {"entity_id": Config().entite("prm"), "old_state": {"state": "unavailable"},
                                         "new_state": {"state": "98765432109876", "last_changed": "2026-12-08T10:00:00+00:00"}}})
        assert s.prm == "98765432109876" and s.base.etat["prm_connu"] == "98765432109876"

    asyncio.run(_avec_serveur(scenario))
