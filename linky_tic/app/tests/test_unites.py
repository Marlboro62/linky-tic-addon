"""Entités du ZLinky publiées dans une autre unité (index en Wh, puissance en kVA) : conversion automatique."""
import asyncio
from datetime import UTC, datetime, timedelta

from linky_tic import service as svc
from linky_tic.config import Config
from linky_tic.historique import facteur_unite

from .test_service import FausseBase, FauxHA


def test_facteurs():
    assert facteur_unite("easf01", "Wh") == 0.001 and facteur_unite("east", "kWh") == 1.0 and facteur_unite("eait", "MWh") == 1000
    assert facteur_unite("smaxsn", "kVA") == 1000 and facteur_unite("ccasn", "kW") == 1000 and facteur_unite("ccasn", "W") == 1
    assert facteur_unite("easf01", None) == 1.0 and facteur_unite("easf01", "°C") == 1.0 and facteur_unite("ltarf", "Wh") == 1.0


class HAenWh(FauxHA):
    async def etats(self):
        e = await super().etats()
        e.append({"entity_id": "sensor.lixee_easf01", "state": "12345678", "attributes": {"unit_of_measurement": "Wh"}})
        e.append({"entity_id": "sensor.lixee_smaxsn", "state": "4.2", "attributes": {"unit_of_measurement": "kVA"}})
        return e

    async def historique(self, ids, a, b):
        t = datetime(2026, 12, 7, 18, 0, tzinfo=UTC)
        return {"sensor.lixee_easf01": [{"s": "12340000", "lu": t.timestamp()}]} if a <= t < b else {}


def test_conversion_temps_reel_et_historique():
    async def scenario():
        base = FausseBase()
        s = svc.Service(Config(), base, HAenWh())
        await s.lire_etats_initiaux()
        assert s.resume_instantane()["index"]["easf01"] == 12345.678 and s.resume_instantane()["smaxsn_va"] == 4200
        assert any("publié en Wh" in str(l) for l in s.journal)
        # Historique (lu sans attributs) : unité actuelle de l'entité
        await s._importer_historique(datetime(2026, 12, 7, tzinfo=UTC), datetime(2026, 12, 8, tzinfo=UTC))
        assert base.r["easf01"][datetime(2026, 12, 7, 18, 0, tzinfo=UTC)] == 12340.0
        # Temps réel : l'unité vient de chaque nouvel état
        t = datetime(2026, 12, 8, 10, 0, tzinfo=UTC)
        await s.sur_changement({"data": {"entity_id": "sensor.lixee_easf01", "new_state": {
            "state": "12346000", "last_changed": t.isoformat(), "attributes": {"unit_of_measurement": "Wh"}}}})
        assert base.r["easf01"][t] == 12346.0
        # L'utilisateur passe l'entité en kWh : plus de conversion
        t2 = t + timedelta(minutes=5)
        await s.sur_changement({"data": {"entity_id": "sensor.lixee_easf01", "new_state": {
            "state": "12346.5", "last_changed": t2.isoformat(), "attributes": {"unit_of_measurement": "kWh"}}}})
        assert base.r["easf01"][t2] == 12346.5

    asyncio.run(scenario())
