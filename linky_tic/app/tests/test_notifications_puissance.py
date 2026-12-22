"""Notifications (alertes et dédoublonnage), analyse de la puissance souscrite, plages HC du distributeur."""

import asyncio
import json
from datetime import date, datetime, timedelta

from linky_tic import comparatif as cmp
from linky_tic import mqtt_export as mq
from linky_tic import notifications as nt
from linky_tic import puissance as pu
from linky_tic import service as svc
from linky_tic.config import Config
from linky_tic.tarifs import PARIS

from .test_service import FausseBase, FauxHA

AUJ = date(2026, 12, 9)
MAINTENANT = datetime(2026, 12, 9, 20, 30, tzinfo=PARIS)


def contenu(**k):
    c = {"instantane": {"couleur_demain": "ROUGE", "sinsts_va": 1200, "smaxsn_va": 5600, "puissance_souscrite_kva": 6,
                        "tic_en_ligne": True},
         "reseau/pp": {"jours": [{"jour": "2026-12-10", "statut": "pp"}]},
         "reseau/ejp": {"demain": True},
         "reseau/ecowatt": {"jours": [{"jour": "2026-12-10", "niveau": 2, "publie": True},
                                      {"jour": "2026-12-11", "niveau": 3, "publie": True}]},
         "mensuel": {"statut": "depassement", "mois": "2026-12-01", "total": 102.5, "mensualite": 75, "ecart": -27.5,
                     "jours_donnees": 8}}
    c.update(k)
    return c


def test_alertes():
    cfg = nt.ConfigNotif.depuis({"actif": True, "alertes": {"ejp_demain": True}})
    cles = [a.cle for a in nt.evaluer(cfg, contenu(), AUJ, MAINTENANT)]
    assert cles == ["rouge:2026-12-10", "pp:2026-12-10", "ejp:2026-12-10", "ecowatt:2026-12-10:2",
                    "mensualite:2026-12", "puissance:2026-12-09"]  # EcoWatt d'après-demain : pas encore
    # Seuil de puissance relevé, alertes décochées, TIC muette
    cfg = nt.ConfigNotif.depuis({"seuil_puissance": 100, "alertes": {"rouge_demain": False, "mensualite": False}})
    inst = {**contenu()["instantane"], "tic_en_ligne": False, "tic_derniere": "2026-12-09T18:02:00+01:00"}
    cles = [a.cle for a in nt.evaluer(cfg, contenu(instantane=inst), AUJ, MAINTENANT)]
    assert "rouge:2026-12-10" not in cles and "puissance:2026-12-09" not in cles
    assert "tic:2026-12-09T18:02:00+01:00" in cles
    # Début de mois : moins de 7 jours de données, l'estimation n'est pas assez sûre pour alerter
    debut_mois = {**contenu()["mensuel"], "jours_donnees": 3}
    assert not [a for a in nt.evaluer(nt.ConfigNotif.depuis({}), contenu(mensuel=debut_mois), AUJ, MAINTENANT)
                if a.cle.startswith("mensualite")]
    # Jour EcoWatt « par défaut » (non publié) : pas d'alerte
    eco = {"jours": [{"jour": "2026-12-09", "niveau": 3, "publie": False}]}
    assert not [a for a in nt.evaluer(cfg, contenu(**{"reseau/ecowatt": eco}), AUJ, MAINTENANT) if a.cle.startswith("ecowatt")]


def test_zlinky_muet():
    """Une coupure brève (broker MQTT redémarré) n'alerte pas ; l'heure affichée est celle de Paris."""
    cfg = nt.ConfigNotif.depuis({})

    def alerte(derniere, demarrage=None, en_ligne=False):
        inst = {"tic_en_ligne": en_ligne, "tic_derniere": derniere}
        return next((a for a in nt.evaluer(cfg, {"instantane": inst}, AUJ, MAINTENANT, demarrage) if a.cle.startswith("tic:")), None)

    assert alerte("2026-12-09T19:27:00+00:00") is None  # 20 h 27 à Paris : 3 minutes de silence
    assert alerte("2026-12-09T19:15:00+00:00") is None  # 15 minutes tout juste
    a = alerte("2026-12-09T17:39:48+00:00")
    assert a.message == ("Aucune valeur du compteur depuis le mercredi 9 décembre à 18 h 39 : "
                         "vérifiez le ZLinky et Zigbee2MQTT.")
    assert alerte("2026-12-09T17:39:48+00:00", en_ligne=True) is None
    # Rien reçu : le silence se compte depuis le démarrage de l'add-on
    assert alerte(None) is None and alerte(None, MAINTENANT - timedelta(minutes=5)) is None
    a = alerte(None, MAINTENANT - timedelta(minutes=20))
    assert a.cle == "tic:2026-12-09" and "depuis le démarrage de l'add-on, le mercredi 9 décembre à 20 h 10" in a.message


def test_appel_de_service():
    a = nt.Alerte("rouge:2026-12-10", "t", "m")
    assert nt.appel(nt.ConfigNotif.depuis({}), a) == (
        "persistent_notification", "create", {"title": "t", "message": "m", "notification_id": "linky_tic_rouge"})
    assert nt.appel(nt.ConfigNotif.depuis({"service": "notify.mobile_app_pixel"}), a) == (
        "notify", "mobile_app_pixel", {"title": "t", "message": "m"})
    assert nt.ConfigNotif.depuis({"service": "nimporte"}).service == "persistent_notification.create"


def test_envoi_une_seule_fois(monkeypatch):
    monkeypatch.setattr(svc, "aujourd_hui", lambda: AUJ)
    monkeypatch.setattr(svc, "maintenant", lambda: MAINTENANT)
    appels = []

    class HA(FauxHA):
        async def commande(self, type_, delai=300, **d):
            appels.append((type_, d))

    s = svc.Service(Config(), FausseBase(), HA())
    s.ha.connecte.set()

    async def contenu_mqtt():
        return contenu()

    s.contenu_mqtt = contenu_mqtt

    async def scenario():
        await s.enregistrer_notifications({"actif": True, "alertes": {"ecowatt": False, "puissance": False}})
        premiers = await s.verifier_notifications()
        seconds = await s.verifier_notifications()
        return premiers, seconds

    premiers, seconds = asyncio.run(scenario())
    assert premiers == ["🔴 Jour Tempo ROUGE demain", "⚡ Jour PP demain", "💶 Mensualité dépassée ce mois-ci"]
    assert seconds == [] and len(appels) == 3
    assert appels[0] == ("call_service", {"domain": "persistent_notification", "service": "create", "service_data": {
        "title": "🔴 Jour Tempo ROUGE demain", "message": appels[0][1]["service_data"]["message"],
        "notification_id": "linky_tic_rouge"}})


def test_puissance_souscrite():
    jours = [{"jour": date(2026, 1, 1) + timedelta(days=k), "pmax_va": 3000 + (k % 10) * 100} for k in range(300)]
    jours[40]["pmax_va"], jours[41]["pmax_va"] = 6460, 5500
    a = pu.analyser(jours, 6, {3: 12.0, 6: 15.8, 9: 19.6})
    assert (a["max_va"], a["jours_dessus"], a["jours_proches"], a["conseil"]) == (6460, 1, 2, "garder")
    assert (a["ecart_inferieur_an"], a["ecart_superieur_an"]) == (-45.6, 45.6) and a["taux_max"] == 107.7
    petits = [{"jour": date(2026, 1, 1) + timedelta(days=k), "pmax_va": 1800} for k in range(30)]
    assert pu.analyser(petits, 6)["conseil"] == "baisser" and pu.analyser(petits, 6)["cible"] == 3
    gros = [{"jour": date(2026, 1, 1) + timedelta(days=k), "pmax_va": 6300} for k in range(30)]
    assert pu.analyser(gros, 6)["conseil"] == "monter"
    assert pu.analyser([], 6) is None and pu.analyser(jours, None) is None
    assert pu.taux_charge(1500, 6) == 25.0 and pu.taux_charge(None, 6) is None


def test_plages_distributeur_ecarte_les_valeurs_fugaces():
    ch = []
    for k in range(8):
        j = date(2026, 11, 25) + timedelta(days=k)
        ch.append((datetime(j.year, j.month, j.day, 6, 0, tzinfo=PARIS), 4))
        ch.append((datetime(j.year, j.month, j.day, 22, 0, tzinfo=PARIS), 3))
        if k == 3:  # reconnexion du ZLinky : ancienne valeur republiée une minute
            ch.append((datetime(j.year, j.month, j.day, 18, 50, tzinfo=PARIS), 3))
            ch.append((datetime(j.year, j.month, j.day, 18, 51, tzinfo=PARIS), 4))
    assert cmp.plages_distributeur(ch, PARIS) == "22:00-06:00"
    assert cmp.plages_distributeur(ch[:3], PARIS) is None  # trop peu de jours


def test_decouverte_index_nommes_et_injection():
    cfg = mq.ConfigMqtt.depuis({})
    t = dict(mq.decouverte("1", cfg, "v", ngtf="TEMPO"))
    i3 = json.loads(t["homeassistant/sensor/linky_tic_1/index_03/config"])
    assert i3["name"] == "Index HC Blanc" and "enabled_by_default" not in i3
    assert "homeassistant/sensor/linky_tic_1/index_injection/config" not in t
    autre = dict(mq.decouverte("1", cfg, "v", ngtf="HC/HP", avec_injection=True))
    i3 = json.loads(autre["homeassistant/sensor/linky_tic_1/index_03/config"])
    assert i3["name"] == "Index EASF03" and i3["enabled_by_default"] is False
    assert "homeassistant/sensor/linky_tic_1/index_injection/config" in autre


def test_decouverte_republiee_seulement_si_elle_change(monkeypatch):
    """La découverte n'est renvoyée que si elle change, au plus tard après une heure, ou sur demande ; le contenu
    est calculé une fois pour l'export et les notifications."""
    courant = [MAINTENANT]

    def horloge():
        return courant[0]

    monkeypatch.setattr(svc, "maintenant", horloge)
    monkeypatch.setattr(svc, "aujourd_hui", lambda: AUJ)
    envois = []

    async def publier(cfg, messages, conserves=()):
        envois.append(len(conserves))
        return len(messages) + len(conserves)

    monkeypatch.setattr(svc.mq, "publier", publier)
    s = svc.Service(Config(), FausseBase(), FauxHA())
    s.prm = "1"
    calculs = []

    async def contenu_mqtt():
        calculs.append(1)
        return {"instantane": {"tarif_en_cours": {"couleur": "BLANC", "tarif": "HP"}}, "etat": {"en_ligne": True}}

    s.contenu_mqtt = contenu_mqtt

    async def scenario():
        await s.base.ecrire_etat("mqtt", {"actif": True, "broker_ha": False, "hote": "h"})
        for minutes in (0, 5, 10):  # première publication, puis rien de changé
            courant[0] = MAINTENANT + timedelta(minutes=minutes)
            await s.publier_mqtt()
        courant[0] = MAINTENANT + timedelta(minutes=11)
        await s.contenu_partage()  # notifications du même cycle : pas de nouveau calcul
        courant[0] = MAINTENANT + timedelta(minutes=70)  # plus d'une heure : rappel
        await s.publier_mqtt()
        courant[0] = MAINTENANT + timedelta(minutes=75)
        await s.publier_mqtt(forcer_decouverte=True)  # bouton « Publier maintenant »
        courant[0] = MAINTENANT + timedelta(minutes=80)
        await s.base.ecrire_etat("mqtt", {**await s.base.lire_etat("mqtt"), "hote": "autre"})  # autre broker
        await s.publier_mqtt()

    asyncio.run(scenario())
    n = len(mq.ENTITES) - sum("injection" in e[9] for e in mq.ENTITES)  # sans injection
    assert envois == [n, 0, 0, n, n, n]
    # 0, 5, 10, 70, 75 (forcé : contenu frais) et 80 ; la minute 11 réutilise le contenu de la minute 10
    assert len(calculs) == 6


def test_prix_du_kwh_en_cours(monkeypatch):
    from linky_tic.prix import LignePrix

    monkeypatch.setattr(svc, "aujourd_hui", lambda: AUJ)
    base = FausseBase()
    base.prix = {(date(2026, 8, 1), "BLANC", "HP"): 0.1921, (date(2026, 8, 1), "BLANC", "HC"): 0.1536,
                 (date(2025, 8, 1), "BLANC", "HP"): 0.18}
    s = svc.Service(Config(), base, FauxHA())
    s.instantane["ltarf"] = {"etat": "HP BLANC"}
    c = asyncio.run(s.contenu_mqtt())
    assert c["instantane"]["prix_kwh"] == 0.1921
    # Topic « prix » : grille en vigueur (la plus récente) ; les couleurs sans prix restent vides
    assert c["prix"]["BLANC"] == {"HC": 0.1536, "HP": 0.1921} and c["prix"]["ROUGE"] == {"HC": None, "HP": None}
    t = dict(mq.topics("1", "linky_tic", {"prix": c["prix"]}))
    assert json.loads(t["linky_tic/1/prix"])["BLANC"]["HP"] == 0.1921 and mq.categorie("linky_tic/1/prix", "linky_tic") == "Prix"
    d = dict(mq.decouverte("1", mq.ConfigMqtt.depuis({}), "v"))
    pb = json.loads(d["homeassistant/sensor/linky_tic_1/prix_blanc_hp/config"])
    assert (pb["name"], pb["state_topic"], pb["unit_of_measurement"]) == ("Prix blanc HP", "linky_tic/1/prix", "EUR/kWh")
    assert "value_json.BLANC.HP" in pb["value_template"]
    assert json.loads(d["homeassistant/sensor/linky_tic_1/prix_bleu_hc/config"])["json_attributes_topic"] == "linky_tic/1/prix"
    conf = json.loads(dict(mq.decouverte("1", mq.ConfigMqtt.depuis({}), "v"))["homeassistant/sensor/linky_tic_1/prix_kwh/config"])
    assert (conf["unit_of_measurement"], conf["suggested_display_precision"]) == ("EUR/kWh", 4) and "device_class" not in conf
    assert LignePrix  # (import utilisé)
