"""Réglages facultatifs : date d'arrivée dans le logement et compteur monophasé ou triphasé."""
import asyncio
from datetime import UTC, datetime, timedelta

import pytest

from linky_tic import puissance as pu
from linky_tic import service as svc
from linky_tic import source_mqtt as smq
from linky_tic.config import Config

from .test_service import FausseBase, FauxHA


class HATriphase(FauxHA):
    async def etats(self):
        return [*await super().etats(), {"entity_id": "sensor.lixee_smaxsn2", "state": "2300", "attributes": {}}]


def test_reglages_partiels():
    async def scenario():
        s = svc.Service(Config(), FausseBase(), FauxHA())
        assert await s.arrivee() is None
        await s.enregistrer_reglages({"debut_periode": "22/12"})
        await s.enregistrer_reglages({"arrivee": "2026-01-28"})
        r = await s.enregistrer_reglages({"compteur": "tri"})
        assert r == {"debut_periode": "22/12", "arrivee": "2026-01-28", "compteur": "tri"}
        assert str(await s.arrivee()) == "2026-01-28" and await s.triphase()
        for faux in ({"arrivee": "28/01"}, {"arrivee": "2099-01-01"}, {"compteur": "quadri"}):
            with pytest.raises(ValueError):
                await s.enregistrer_reglages(faux)
        assert (await s.enregistrer_reglages({"arrivee": None}))["arrivee"] is None and await s.arrivee() is None

    asyncio.run(scenario())


@pytest.mark.parametrize(("ha", "attendu"), [(FauxHA, False), (HATriphase, True)])
def test_triphase_detecte_dans_home_assistant(ha, attendu):
    async def scenario():
        s = svc.Service(Config(), FausseBase(), ha())
        await s.lire_etats_initiaux()
        assert await s.triphase() is attendu
        if attendu:
            assert await s.analyser_puissance() is None  # maximum d'une seule phase : pas de conseil
            await s.enregistrer_reglages({"compteur": "mono"})
            assert not await s.triphase()  # le réglage l'emporte sur la détection

    asyncio.run(scenario())


def test_triphase_detecte_par_mqtt():
    async def scenario():
        s = svc.Service(Config(), FausseBase(), FauxHA())
        await s.sur_valeurs_mqtt(smq.lire({"apparent_power": 500, "apparent_power_ph_b": 700, "total_apparent_power": 1200}))
        assert s.resume_instantane()["sinsts_va"] == 1200 and await s.triphase()

    asyncio.run(scenario())


def test_entite_de_la_phase_1_signalee():
    async def scenario():
        c = Config()
        c.entites = {**c.entites, "sinsts": "sensor.lixee_sinsts1"}
        s = svc.Service(c, FausseBase(), HATriphase())
        await s.lire_etats_initiaux()
        assert any("SINSTS (total)" in str(l) for l in s.journal)

    asyncio.run(scenario())


@pytest.mark.parametrize(("valeur", "unite", "tri", "attendu"), [
    (6, "kVA", None, 6), (9, None, False, 9), (12, None, True, 12), (36, "kVA", True, 36), (18, "kVA", None, 18),
    (60, None, None, 12), (60, "kVA", False, 12), (45, None, None, 9),  # ampères en monophasé
    (20, None, True, 12), (20, "kVA", None, 12), (60, None, True, 36), (25, None, True, 15),  # ampères par phase
    (30, "A", None, 6), (30, None, False, 6), (30, None, None, 30), (30, "A", True, 18), (15, "A", False, 3),
    (7, "kVA", None, 7), (0, None, None, None), (None, None, None, None)])
def test_puissance_souscrite_en_amperes(valeur, unite, tri, attendu):
    assert pu.souscrite_kva(valeur, unite, tri) == attendu


def test_puissance_convertie_dans_le_service():
    async def scenario():
        s = svc.Service(Config(), FausseBase(), FauxHA())
        await s.sur_valeurs_mqtt(smq.lire({"available_power": 60}))
        assert s.puissance_kva == 12
        await s.sur_valeurs_mqtt(smq.lire({"available_power": 60, "apparent_power_ph_b": 700}))  # triphasé reconnu ensuite
        assert s.puissance_kva == 36
        await s.enregistrer_reglages({"compteur": "mono"})
        assert s.puissance_kva == 12 and sum("ampères" in str(l) for l in s.journal) == 3
        s = svc.Service(Config(puissance_souscrite_kva=9), FausseBase(), FauxHA())
        await s.sur_valeurs_mqtt(smq.lire({"available_power": 60}))
        assert s.puissance_kva == 9  # l'option de l'add-on l'emporte

    asyncio.run(scenario())


@pytest.mark.parametrize(("phase2", "etat", "attendu"), [
    ("sensor.linky_papa_imax2", "60", True), ("sensor.linky_papa_iinst2", "4", True), ("sensor.linky_papa_iinst2", "0", False),
    ("sensor.linky_papa_imax2", "unknown", False), ("sensor.linky_papa_imax2", "65535", False), ("sensor.autre_iinst2", "4", False)])
def test_triphase_detecte_en_mode_historique(phase2, etat, attendu):
    class Historique(FauxHA):
        async def etats(self):
            return [{"entity_id": "sensor.linky_papa_papp", "state": "1500", "attributes": {}},
                    {"entity_id": "sensor.linky_papa_isousc", "state": "20", "attributes": {"unit_of_measurement": "A"}},
                    {"entity_id": phase2, "state": etat, "attributes": {}}]

    async def scenario():
        cfg = Config(entites={"sinsts": "sensor.linky_papa_papp", "pref": "sensor.linky_papa_isousc"})
        s = svc.Service(cfg, FausseBase(), Historique())
        await s.lire_etats_initiaux()
        assert await s.triphase() is attendu
        assert s.puissance_kva == 12  # 20 A par phase

    asyncio.run(scenario())


def test_maximum_du_jour_sans_smaxsn():
    """Sans SMAXSN, chaque hausse de la puissance lissée est notée ; le vrai maximum du compteur l'emporte."""
    t = datetime(2026, 12, 28, 12, 0, tzinfo=UTC)

    async def scenario(smaxsn=None):
        s = svc.Service(Config(), FausseBase(), FauxHA())
        if smaxsn is not None:
            await s._traiter_valeur("smaxsn", smaxsn, t, "")
        for k, va in enumerate((800, 2500, 1200, "unavailable", 3100)):
            await s._traiter_valeur("sinsts", va, t + timedelta(hours=k), "")
        await s._traiter_valeur("sinsts", "unavailable", datetime(2026, 12, 28, 23, 0, tzinfo=UTC), "")
        await s._traiter_valeur("sinsts", 5000, datetime(2026, 12, 28, 23, 1, tzinfo=UTC), "")  # 0 h 01 : ignoré
        await s._traiter_valeur("sinsts", "unavailable", datetime(2026, 12, 28, 23, 2, tzinfo=UTC), "")
        await s._traiter_valeur("sinsts", 700, datetime(2026, 12, 28, 23, 5, tzinfo=UTC), "")  # jour suivant
        return list(s.base.r.get("smaxsn", {}).values())

    assert asyncio.run(scenario()) == [800, 2500, 3100, 700]
    assert asyncio.run(scenario("0"))[-4:] == [800, 2500, 3100, 700]
    assert asyncio.run(scenario("4200")) == [4200, 700]  # le lendemain, SMAXSN pas encore reçu : estimé


def test_maximum_du_jour_lisse_comme_enedis():
    """Un pic bref est amorti comme dans le compteur (Enedis : 5,93 kVA pour 8,19 kVA instantanés) ; un long compte en entier."""
    t = datetime(2026, 12, 29, 18, 0, tzinfo=UTC)

    async def scenario(duree, pas=None):
        s = svc.Service(Config(), FausseBase(), FauxHA())
        await s._traiter_valeur("sinsts", 1800, t, "")
        pic = t + timedelta(minutes=57)
        for k in range(0, duree, pas or duree):
            await s._traiter_valeur("sinsts", 8190, pic + timedelta(seconds=k), "")
        await s._traiter_valeur("sinsts", 4000, pic + timedelta(seconds=duree), "")
        return max(s.base.r["smaxsn"].values())

    assert asyncio.run(scenario(5)) < 2500
    assert 5800 <= asyncio.run(scenario(87)) <= 6000
    assert asyncio.run(scenario(87, pas=1)) == asyncio.run(scenario(87))  # valeurs répétées ou non : même résultat
    assert asyncio.run(scenario(1800)) == 8190


def test_maximum_du_jour_smaxsn_fige():
    """Une valeur de SMAXSN restée figée depuis un autre jour ne bloque plus l'estimation (sauf en triphasé)."""
    t = datetime(2026, 12, 28, 12, 0, tzinfo=UTC)

    async def scenario(age, triphase=False):
        s = svc.Service(Config(), FausseBase(), FauxHA())
        s.triphase_detecte = triphase
        s.instantane["smaxsn"] = {"etat": "4200", "instant": (t - age).isoformat()}
        await s._traiter_valeur("sinsts", 1800, t, "")
        return list(s.base.r.get("smaxsn", {}).values())

    assert asyncio.run(scenario(timedelta(days=2))) == [1800]
    assert asyncio.run(scenario(timedelta(hours=2))) == []
    assert asyncio.run(scenario(timedelta(days=2), triphase=True)) == []
