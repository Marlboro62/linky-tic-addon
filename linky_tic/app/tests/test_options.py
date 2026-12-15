"""Options tarifaires hors Tempo : base et heures creuses."""
import json
from datetime import date, datetime, timedelta

from linky_tic import mqtt_export as mq
from linky_tic.comparatif import comparer
from linky_tic.moteur import Donnees, calculer
from linky_tic.prix import Grille, LignePrix
from linky_tic.tarifs import COULEURS, INDEX_PAR_OPTION, PARIS, TARIFS, option_depuis_ngtf


def test_option_depuis_ngtf():
    assert option_depuis_ngtf("TEMPO") == "TEMPO"
    assert option_depuis_ngtf("BBR") == "TEMPO"
    assert option_depuis_ngtf("     BASE       ") == "BASE"
    assert option_depuis_ngtf("H PLEINE/CREUSE") == "HC"
    assert option_depuis_ngtf("HC..") == "HC"
    assert option_depuis_ngtf(None) is None
    assert option_depuis_ngtf("unknown") is None


def _grille(hc: float, hp: float) -> Grille:
    return Grille([LignePrix(date(2000, 1, 1), c, t, hc if t == "HC" else hp) for c in COULEURS for t in TARIFS])


def _index(h0: int = 0, pas: float = 0.5, heures: int = 96):
    t0 = datetime(2026, 12, 1, tzinfo=PARIS)
    return [(t0 + timedelta(hours=h), 1000 + pas * h) for h in range(h0, h0 + heures)]


def test_moteur_base_sans_couleur():
    d = Donnees(index={"easf01": _index()}, correspondance=INDEX_PAR_OPTION["BASE"], grille=_grille(0.19, 0.19),
                tempo=False)
    jr = calculer(d, date(2026, 12, 2), date(2026, 12, 2)).jours[date(2026, 12, 2)]
    assert jr.total == 12.0 and jr.couleur is None
    assert round(jr.cout, 2) == round(12 * 0.19, 2)


def test_moteur_hc_hp():
    t0 = datetime(2026, 12, 1, tzinfo=PARIS)
    # HC la nuit (0 h – 6 h) sur EASF01, HP le jour sur EASF02
    hc, hp, a, b = [], [], 100.0, 200.0
    for h in range(96):
        t = t0 + timedelta(hours=h)
        hc.append((t, a)); hp.append((t, b))
        if t.hour < 6:
            a += 1.0
        else:
            b += 0.5
    d = Donnees(index={"easf01": hc, "easf02": hp}, correspondance=INDEX_PAR_OPTION["HC"], grille=_grille(0.16, 0.21),
                tempo=False)
    jr = calculer(d, date(2026, 12, 2), date(2026, 12, 2)).jours[date(2026, 12, 2)]
    assert jr.hc == 6.0 and jr.hp == 9.0 and jr.couleur is None
    assert round(jr.cout, 4) == round(6 * 0.16 + 9 * 0.21, 4)


def test_decouverte_base_et_hc():
    cfg = mq.ConfigMqtt(hote="h", prefixe="linky_tic")
    base = dict(mq.decouverte("12345678901234", cfg, option="BASE"))
    noms = {t.split("/")[-2]: json.loads(v)["name"] for t, v in base.items()}
    assert noms["index_01"] == "Index Base" and noms["prix_bleu_hp"] == "Prix Base"
    assert not any(k.startswith(("prix_blanc", "prix_rouge", "couleur_hier")) for k in noms)
    assert "conso_hier_hc" not in noms and "prix_bleu_hc" not in noms
    i2 = json.loads(base["homeassistant/sensor/linky_tic_12345678901234/index_02/config"])
    assert i2["enabled_by_default"] is False
    hc = {t.split("/")[-2]: json.loads(v)["name"] for t, v in mq.decouverte("12345678901234", cfg, ngtf="H PLEINE/CREUSE")}
    assert hc["index_01"] == "Index HC" and hc["index_02"] == "Index HP" and hc["prix_bleu_hc"] == "Prix HC"
    assert "conso_hier_hc" in hc


def test_comparatif_grille_saisie_base():
    from linky_tic import comparatif as cmp

    lignes = [{"debut": datetime(2026, 12, 1, 12, tzinfo=PARIS) + timedelta(minutes=30 * i), "kwh": 0.5, "couleur": None} for i in range(48)]
    conso = cmp.ventiler(lignes, cmp.lire_plages("22:00-06:00"), None)
    res = comparer(conso, [], 6, None, {"base_price": 0.2, "subscription_price": 15.0}, "BASE")
    ref = next(l for l in res["offres"] if l["actuel"])
    assert ref["type"] == "BASE" and ref["energie"] == round(conso.kwh * 0.2, 2)


def test_service_option_detectee_et_contrat(monkeypatch):
    import asyncio

    import pytest

    from linky_tic import service as svc
    from linky_tic.config import Config

    from .test_service import FausseBase, FauxHA

    async def scenario():
        s = svc.Service(Config(), FausseBase(), FauxHA())
        relances = []

        async def recalcul():
            relances.append(1)

        monkeypatch.setattr(s, "recalculer_tout", recalcul)
        assert s.option == "TEMPO" and s.option_connue is None
        await s.noter_ngtf("     BASE       ")
        await asyncio.sleep(0)
        assert s.option == "BASE" and not s.tempo and relances
        assert s.correspondance == {"easf01": ("BLEU", "HP")}
        assert s.serie_statistique("BLEU", "HP") == ("base", "Base")
        with pytest.raises(ValueError, match="Base"):
            await s.appliquer_contrat("EDF", "Tempo", "TEMPO", 6)
        # Option forcée dans les réglages : NGTF ignoré
        s.cfg.option_tarifaire = "HC"
        assert s.option == "HC" and s.serie_statistique("BLEU", "HC") == ("hc", "HC")

    asyncio.run(scenario())


def test_rafraichir_aujourdhui_au_plus_une_fois_par_minute(monkeypatch):
    import asyncio

    from linky_tic import service as svc
    from linky_tic.config import Config

    from .test_service import FausseBase, FauxHA

    async def scenario():
        s = svc.Service(Config(), FausseBase(), FauxHA())
        appels = []

        async def recalculer(a, b):
            appels.append((a, b))

        monkeypatch.setattr(s, "recalculer", recalculer)
        await s.rafraichir_aujourdhui()
        await s.rafraichir_aujourdhui()  # moins d'une minute après : rien
        assert len(appels) == 1 and appels[0][0] == appels[0][1] == svc.aujourd_hui()
        await s.rafraichir_aujourdhui(intervalle=0)
        assert len(appels) == 2

    asyncio.run(scenario())
