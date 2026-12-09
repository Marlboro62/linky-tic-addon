"""Exports InfluxDB / VictoriaMetrics : line protocol, requêtes, export complet vers un faux serveur."""

import asyncio
from datetime import UTC, date, datetime

import aiohttp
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


def test_export_complet_vers_un_faux_serveur(monkeypatch):
    monkeypatch.setattr(svc, "aujourd_hui", lambda: date(2026, 12, 8))
    recu: list[tuple[str, dict, str, str]] = []

    async def ecrire(req: web.Request) -> web.Response:
        recu.append((req.path, dict(req.query), req.headers.get("Authorization", ""), await req.text()))
        return web.Response(status=204)

    async def noms(req: web.Request) -> web.Response:
        return web.json_response({"data": ["linky_tic_jour_total_kwh", "autre_metrique"]})

    async def scenario():
        app = web.Application()
        app.router.add_post("/write", ecrire)
        app.router.add_get("/api/v1/label/__name__/values", noms)
        runner = web.AppRunner(app)
        await runner.setup()
        site = web.TCPSite(runner, "127.0.0.1", 0)
        await site.start()
        port = site._server.sockets[0].getsockname()[1]
        try:
            s = svc.Service(Config(), FausseBase(), FauxHA())
            await s.demarrer()
            await s.enregistrer_config_export("victoriametrics", {"url": f"http://127.0.0.1:{port}", "base": "linky", "actif": True,
                                                                  "utilisateur": "Marlboro62", "mot_de_passe": "secret"})
            # un mot de passe vide dans le formulaire garde celui enregistré
            await s.enregistrer_config_export("victoriametrics", {"url": f"http://127.0.0.1:{port}", "base": "linky", "actif": True,
                                                                  "utilisateur": "Marlboro62", "mot_de_passe": ""})
            premier = await s.exporter("victoriametrics")
            second = await s.exporter("victoriametrics")
            async with aiohttp.ClientSession() as session:
                m = await exp.metriques(session, await s.config_export("victoriametrics"))
            return premier, second, m
        finally:
            await runner.cleanup()

    premier, second, m = asyncio.run(scenario())
    assert premier["resultat"] == "ok" and premier["depuis"] == "2026-11-02" and premier["lignes"] > 30
    assert second["depuis"] == "2026-12-05" and second["lignes"] < premier["lignes"]  # ensuite, 3 derniers jours
    chemin, params, auth, corps = recu[0]
    assert chemin == "/write" and params["db"] == "linky" and auth.startswith("Basic ")
    assert "linky_tic_jour,couleur=ROUGE,prm=12345678901234" in corps
    assert m == ["linky_tic_jour_total_kwh"]


def test_echec_d_export_enregistre(monkeypatch):
    monkeypatch.setattr(svc, "aujourd_hui", lambda: date(2026, 12, 8))

    async def scenario():
        s = svc.Service(Config(), FausseBase(), FauxHA())
        await s.demarrer()  # des données à envoyer, vers un port fermé
        await s.enregistrer_config_export("influxdb", {"url": "http://127.0.0.1:9", "base": "x", "actif": True})
        return await s.exporter("influxdb")

    e = asyncio.run(scenario())
    assert e["resultat"].startswith("échec") and not e.get("historique_envoye")  # l'historique sera renvoyé
