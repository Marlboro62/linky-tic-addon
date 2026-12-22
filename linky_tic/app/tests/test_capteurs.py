"""Capteurs Home Assistant sans MQTT : écriture directe (« rest »), configuration YAML et changements de mode."""

import asyncio
from datetime import date

import pytest

from linky_tic import capteurs as cap
from linky_tic import mqtt_export as mq
from linky_tic import service as svc
from linky_tic.config import Config

from .test_service import FausseBase, FauxHA

AUJ = date(2026, 12, 21)
CONSO = "sensor.linky_tic_consommation_aujourd_hui"


class HA(FauxHA):
    """Home Assistant qui garde les états écrits ; `autres` : entités d'une autre intégration."""

    def __init__(self, autres=()):
        super().__init__()
        self.autres, self.supprimes = list(autres), []

    async def etats(self):
        return [{"entity_id": e, "state": "1", "attributes": {}} for e in self.autres] + [
            {"entity_id": e, "state": v, "attributes": a} for e, (v, a) in self.ecrits.items()]

    async def supprimer_etat(self, e):
        self.supprimes.append(e)
        self.ecrits.pop(e, None)


@pytest.fixture
def creer(monkeypatch):
    monkeypatch.setattr(svc, "aujourd_hui", lambda: AUJ)
    monkeypatch.setattr(svc, "DELAI_RETRAIT_MQTT", 0)
    envois = []

    def f(option="TEMPO", autres=(), broker=True):
        s = svc.Service(Config(prm="12345678901234", option_tarifaire=option), FausseBase(), HA(autres))
        s.base.j[AUJ] = {"jour": AUJ, "total_kwh": 12.5, "hc_kwh": 5.0, "hp_kwh": 7.5, "cout": 1.9, "couleur": "BLEU", "pmax_va": None, "pmax_heure": None}

        async def publier(cfg, messages, conserves=()):
            if not broker:
                raise OSError("connexion refusée")
            envois.append((messages, list(conserves)))
            return len(messages) + len(conserves)
        monkeypatch.setattr(mq, "publier", publier)
        s.envois = envois
        return s
    return f


def passer(s, *modes):
    async def scenario():
        return [await s.enregistrer_capteurs(m if isinstance(m, dict) else {"mode": m}) for m in modes]
    return asyncio.run(scenario())


def test_noms_comme_home_assistant():
    assert cap.slug("Consommation aujourd'hui") == "consommation_aujourd_hui"
    assert cap.slug("Puissance souscrite : conseil") == "puissance_souscrite_conseil" and cap.slug("Écart avec la mensualité") == "ecart_avec_la_mensualite"
    for o in ("TEMPO", "HC", "BASE"):  # aucun doublon : une entité en écraserait une autre
        l = [f"{e[1]}.{cap.slug(e[3])}" for e in mq.entites(None, True, o)]
        assert len(l) == len(set(l))


def test_valeurs():
    c = {"a": {"x": {"y": 3}, "oui": True, "non": False, "s": "normal", "nul": None}}
    v = lambda champ, comp="sensor", o="": cap.valeur(c, "a", champ, comp, o)  # noqa: E731
    assert v("x.y") == 3 and v("nul.jour") is None and v("absent") is None and cap.valeur(c, "b", "x", "sensor", "") is None
    assert (v("oui", o="ouinon"), v("non", o="ouinon"), v("nul", o="ouinon")) == ("Oui", "Non", None)
    assert v("s", o="statut") == "Normal" and v("oui", "binary_sensor") is True and v("nul", "binary_sensor") is None


def test_par_defaut_rien_ne_change(creer):
    s = creer()
    assert asyncio.run(s.config_capteurs())["mode"] == "aucun" and not s.ha.ecrits


def test_mode_direct(creer):
    s = creer()
    assert "capteurs écrits" in passer(s, "rest")[0]
    etat, a = s.ha.ecrits[CONSO]
    assert etat == 12.5 and a["hp_kwh"] == 7.5 and a["unit_of_measurement"] == "kWh" and a["jour"] == "2026-12-21"
    assert s.ha.ecrits["binary_sensor.linky_tic_tic_en_ligne"][0] in ("on", "off")
    assert s.ha.ecrits["sensor.linky_tic_couleur_tempo_demain"][0] == "unknown"  # pas encore annoncée
    assert not any("easf" in e for e in s.ha.ecrits) and not s.envois
    n = len(s.ha.ecrits)
    passer(s, "aucun")
    assert not s.ha.ecrits and len(s.ha.supprimes) == n


def test_entite_d_une_autre_integration_jamais_touchee(creer):
    s = creer(autres=[CONSO])
    passer(s, "rest")
    assert CONSO not in s.ha.ecrits
    assert asyncio.run(s.config_capteurs())["ignores"] == [CONSO]
    passer(s, "aucun")
    assert CONSO not in s.ha.supprimes


def test_second_compteur_avec_un_autre_prefixe(creer):
    s = creer()
    passer(s, "rest", {"mode": "rest", "prefixe": "linky_pac"})
    assert s.ha.ecrits and all(".linky_pac_" in e for e in s.ha.ecrits)  # ceux de l'ancien préfixe sont retirés
    for p in ("Linky PAC", "a.b", "é", "_x"):
        with pytest.raises(ValueError, match="Préfixe"):
            passer(s, {"mode": "rest", "prefixe": p})


def test_mqtt_vers_direct_et_retour(creer):
    s = creer()
    passer(s, "mqtt")
    assert asyncio.run(s.config_capteurs())["mode"] == "mqtt"
    config = [t for t, ch in s.envois[-1][1] if ch]
    assert config
    passer(s, "rest")
    assert {t for t, ch in s.envois[-1][1] if ch == ""} == set(config)  # configurations effacées du broker
    assert s.base.etat["mqtt"]["actif"] and not s.base.etat["mqtt"]["decouverte"] and s.ha.ecrits
    passer(s, "mqtt")
    assert not s.ha.ecrits and asyncio.run(s.config_capteurs())["mode"] == "mqtt"


def test_broker_injoignable(creer):
    s = creer(broker=False)
    with pytest.raises(ValueError, match="injoignable"):
        passer(s, "mqtt")
    assert not (s.base.etat.get("mqtt") or {}).get("actif")
    assert asyncio.run(s.config_capteurs())["mode"] == "aucun"


def test_retour_de_home_assistant_et_decouverte_activee(creer, monkeypatch):
    """Redémarrage de Home Assistant : capteurs réécrits aussitôt. Découverte MQTT activée à part : capteurs directs retirés."""
    s = creer()

    async def scenario():
        vrai = asyncio.sleep
        monkeypatch.setattr(svc.asyncio, "sleep", lambda d: vrai(0.005))
        await s.enregistrer_capteurs({"mode": "rest"})
        t = asyncio.create_task(s.boucle_capteurs())
        await vrai(0.1)
        s.ha.connecte.clear()
        await vrai(0.05)
        s.ha.ecrits.clear()
        s.ha.connecte.set()
        await vrai(0.2)
        assert CONSO in s.ha.ecrits
        await s.base.ecrire_etat("mqtt", {"actif": True, "decouverte": True})
        s.ha.connecte.clear()
        await vrai(0.05)
        s.ha.connecte.set()
        await vrai(0.2)
        assert not s.ha.ecrits
        t.cancel()
    asyncio.run(scenario())


def test_home_assistant_en_cours_de_demarrage(creer, monkeypatch):
    """Rien n'est écrit tant que les autres intégrations ne sont pas chargées : elles garderaient leur nom."""
    s, etat = creer(), {"state": "NOT_RUNNING"}

    async def commande(type_, delai=300, **_):
        assert type_ == "get_config"
        return etat
    s.ha.commande = commande
    with pytest.raises(ValueError, match="démarrer"):
        passer(s, "rest")

    async def scenario():
        vrai = asyncio.sleep
        monkeypatch.setattr(svc.asyncio, "sleep", lambda d: vrai(0.005))
        await s.base.ecrire_etat("capteurs", {"mode": "rest"})
        t = asyncio.create_task(s.boucle_capteurs())
        await vrai(0.1)
        assert not s.ha.ecrits
        s.ha.autres = [CONSO]  # l'autre intégration finit de se charger
        etat["state"] = "RUNNING"
        await vrai(0.2)
        assert s.ha.ecrits and CONSO not in s.ha.ecrits
        t.cancel()
    asyncio.run(scenario())


@pytest.mark.parametrize("option", ["TEMPO", "HC", "BASE"])
def test_yaml(creer, option):
    yaml = pytest.importorskip("yaml")
    s = creer(option)
    texte = cap.yaml(s.entites_ha(), "http://abc-linky-tic:8099")
    assert s.prm not in texte  # donnée personnelle : ce texte se partage
    r = yaml.safe_load(texte)["rest"][0]
    assert r["resource"] == "http://abc-linky-tic:8099/api/capteurs/valeurs"
    valeurs = asyncio.run(s.valeurs_capteurs())
    tous = r["sensor"] + r["binary_sensor"]
    assert len({x["unique_id"] for x in tous}) == len(tous) == len(valeurs)
    assert {x["unique_id"].removeprefix("linky_tic_") for x in tous} == set(valeurs)
    assert valeurs["conso_aujourdhui"] == 12.5 and ("rouge_annonce" in valeurs) == (option == "TEMPO")
    second = yaml.safe_load(cap.yaml(s.entites_ha(), "http://abc-linky-tic:8099", "linky_pac"))["rest"][0]
    pac = second["sensor"] + second["binary_sensor"]
    assert not {x["unique_id"] for x in pac} & {x["unique_id"] for x in tous}  # deux compteurs dans le même Home Assistant
    assert not {x["name"] for x in pac} & {x["name"] for x in tous}
    c = next(x for x in tous if x["unique_id"].endswith("_conso_aujourdhui"))
    assert c["name"] == "Linky TIC Consommation aujourd'hui" and c["value_template"] == "{{ value_json.conso_aujourdhui }}"
