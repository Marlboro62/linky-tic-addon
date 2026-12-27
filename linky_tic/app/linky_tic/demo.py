"""Mode démo : un an de données fictives, sans ZLinky ni Home Assistant.

- Dans l'add-on : option `mode_demo` (base séparée `linky_tic_demo`, rien n'est écrit dans Home Assistant).
- Sur un PC : `python -m linky_tic.demo` (PostgreSQL portable `pgserver`, ou `LINKY_TIC_DEMO_DSN`), puis
  http://localhost:8099.

Les données sont inventées mais crédibles : calendrier Tempo de chaque saison (22 jours rouges en semaine de
décembre à février, 43 blancs, le reste bleu), courbe de charge d'un foyer chauffé à l'électricité (ballon d'eau
chaude en heures creuses, pointes du matin et du soir, effacement les jours rouges). Elles passent par le même
moteur que l'import EDF : index Tempo reconstruits à la demi-heure, puis jours, coûts et puissance max.
"""

from __future__ import annotations

import asyncio
import logging
import math
import os
import random
import tempfile
from datetime import UTC, date, datetime, time, timedelta

from .config import Config
from .decoupage import DEMI_HEURE
from .import_edf import COLONNES_INDEX, DonneesEdf
from .mensuel import Contrat
from .tarifs import PARIS, est_heure_creuse_tempo, jour_tempo

log = logging.getLogger(__name__)

PRM_DEMO = "00000000000000"
PUISSANCE_DEMO = 9  # kVA
DEBUT_INDEX = (8000, 6000, 900, 500, 200, 250)  # kWh, au premier jour


def calendrier_tempo(debut: date, fin: date, graine: int = 62) -> dict[date, str]:
    """Couleur de chaque jour, saison par saison (1er septembre → 31 août)."""
    out: dict[date, str] = {}
    annee = debut.year - (1 if debut.month < 9 else 0)
    while date(annee, 9, 1) <= fin:
        rng = random.Random(graine * 10000 + annee)
        s0, s1 = date(annee, 9, 1), date(annee + 1, 8, 31)
        jours = [s0 + timedelta(days=k) for k in range((s1 - s0).days + 1)]
        rouges_possibles = [j for j in jours if (j.month in (12, 1, 2)) and j.weekday() < 5]
        rouges = set(rng.sample(rouges_possibles, 22))
        blancs_possibles = [j for j in jours if (j.month in (11, 12, 1, 2, 3)) and j.weekday() != 6 and j not in rouges]
        blancs = set(rng.sample(blancs_possibles, 43))
        for j in jours:
            if debut <= j <= fin:
                out[j] = "ROUGE" if j in rouges else "BLANC" if j in blancs else "BLEU"
        annee += 1
    return out


def _puissance(t: datetime, couleur: str, rng: random.Random) -> float:
    """Puissance moyenne (W) de la demi-heure qui commence à t."""
    local = t.astimezone(PARIS)
    h = local.hour + local.minute / 60
    hiver = max(0.0, math.cos(2 * math.pi * (local.timetuple().tm_yday - 15) / 365))  # 1 mi-janvier, 0 l'été
    w = 230.0  # veilles, réfrigérateur, box
    if 6.5 <= h < 8.5:
        w += 650
    if 12 <= h < 13.5:
        w += 450
    if 18 <= h < 22:
        w += 950
    if local.weekday() >= 5 and 9 <= h < 18:
        w += 350
    if h >= 23 or h < 1.5:
        w += 1700  # ballon d'eau chaude en heures creuses
    chauffage = 1400 * hiver ** 1.3
    if not est_heure_creuse_tempo(t):
        chauffage *= 0.35 if couleur == "ROUGE" else 0.8 if couleur == "BLANC" else 1.0  # effacement
    w += chauffage
    return max(120.0, w * rng.gauss(1.0, 0.12))


def donnees_demo(fin: datetime, jours: int = 400, graine: int = 62, option: str = "TEMPO") -> DonneesEdf:
    """Courbe à la demi-heure, index à 0 h et puissance max de chaque jour, jusqu'à `fin` (exclue)."""
    rng = random.Random(graine)
    premier = fin.astimezone(PARIS).date() - timedelta(days=jours)
    couleurs = calendrier_tempo(premier - timedelta(days=1), fin.astimezone(PARIS).date() + timedelta(days=1), graine)
    d = DonneesEdf(fichiers=["démo (données fictives)"])
    index = list(DEBUT_INDEX)
    colonne = {ct: i for i, ct in enumerate(COLONNES_INDEX)}
    t = datetime.combine(premier, time(0), PARIS).astimezone(UTC)
    fin = fin.astimezone(UTC)
    while t + DEMI_HEURE <= fin:
        local = t.astimezone(PARIS)
        if local.hour == 0 and local.minute == 0:
            d.index[local.date()] = tuple(int(v) for v in index)
        couleur = couleurs[jour_tempo(t)]
        w = round(_puissance(t, couleur, rng))
        d.courbe[t] = w
        tarif = "HC" if est_heure_creuse_tempo(t) else "HP"
        index[colonne[(couleur, tarif) if option == "TEMPO" else ("BLEU", "HP" if option == "BASE" else tarif)]] += w * 0.5 / 1000
        j = local.date()
        d.pmax[j] = max(d.pmax.get(j, 0), round(w * rng.uniform(1.15, 1.45), -1))
        t += DEMI_HEURE
    # Journée en cours : sans index de fin, sa couleur serait inconnue et ses heures pleines ne seraient pas comptées
    d.index[(fin - DEMI_HEURE).astimezone(PARIS).date() + timedelta(days=1)] = tuple(int(v) for v in index)
    return d


def stge_demo(couleur_jour: str | None, couleur_demain: str | None) -> str:
    """Registre STGE fictif (mode standard, contact sec ouvert) avec les couleurs du jour et du lendemain."""
    code = {None: 0, "BLEU": 1, "BLANC": 2, "ROUGE": 3}
    v = 0x003AC401 & ~(0xF << 24) | (code[couleur_jour] << 24) | (code[couleur_demain] << 26)
    return f"{v:08X}"


PANNEAUX_DEMO = "sensor.demo_panneaux_energy"
APPAREILS_DEMO = {"cumulus": "Cumulus", "lave_linge": "Lave-linge", "seche_linge": "Sèche-linge",
                  "refrigerateur": "Réfrigérateur", "box": "Box Internet", "television": "Télévision",
                  "eclairage": "Éclairage miroir", "ventilateur": "Ventilateur"}


class HADemo:
    """Remplace le client Home Assistant : états fictifs du ZLinky, rien n'est lu ni écrit dans HA."""

    def __init__(self, couleurs: dict[date, str], option: str = "TEMPO"):
        self.couleurs = couleurs
        self.option = option
        self.connecte = asyncio.Event()
        self.version = "démo"

    async def connecter(self) -> None:
        self.connecte.set()

    async def fermer(self) -> None:
        pass

    async def etats(self) -> list[dict]:
        maintenant = datetime.now(UTC)
        jt = jour_tempo(maintenant)
        couleur = self.couleurs.get(jt, "BLEU")
        h = maintenant.astimezone(PARIS).hour
        demain = self.couleurs.get(jt + timedelta(days=1)) if h >= 20 or h < 6 else None  # reçue à 20 h, effacée à 6 h
        tarif = "HC" if est_heure_creuse_tempo(maintenant) else "HP"
        e = {"sensor.lixee_site_id": PRM_DEMO, "sensor.lixee_pref": str(PUISSANCE_DEMO),
             "sensor.lixee_status_register": stge_demo(couleur, demain),
             "sensor.lixee_current_price": f"{tarif} {couleur}" if self.option == "TEMPO" else
             ("BASE" if self.option == "BASE" else f"HEURES {'CREUSES' if tarif == 'HC' else 'PLEINES'}"),
             "sensor.lixee_current_tarif": {"TEMPO": "TEMPO", "BASE": "BASE", "HC": "H PLEINE/CREUSE"}[self.option],
             "sensor.lixee_sinsts": "1250"}
        instant = maintenant.isoformat()
        return [{"entity_id": k, "state": v, "last_changed": instant} for k, v in e.items()]

    async def statistiques(self, ids, a, b, periode) -> dict:
        return {}

    async def appareils(self) -> list[dict]:
        allume = 18 <= datetime.now(PARIS).hour < 23
        watts = {"eclairage": 4.0 if allume else 0.0, "ventilateur": 0.0}  # leur compteur reste à 0
        return [{"id": f"sensor.demo_{k}_energy", "nom": n, "compris_dans": None, "joignable": True, "watts": watts.get(k),
                 "allume": watts[k] > 0 if k in watts else None, "puissance": f"sensor.demo_{k}_power" if k in watts else None}
                for k, n in APPAREILS_DEMO.items()]

    async def puissances(self, ids, a, b) -> dict:
        """L'éclairage du miroir : 4 W le soir, trop peu pour faire avancer son compteur."""
        out: dict[str, list] = {i: [] for i in ids}
        fin = min(b, datetime.now(UTC).replace(minute=0, second=0, microsecond=0))
        while a < fin:
            for i in ids:
                out[i].append((a, 4.0 if "eclairage" in i and 18 <= a.astimezone(PARIS).hour < 23 else 0.0))
            a += timedelta(hours=1)
        return out

    async def consommations(self, ids, a, b) -> dict:
        """Heures fictives, les mêmes à chaque lecture ; elles s'arrêtent à la dernière heure écoulée."""
        out: dict[str, list] = {i: [] for i in ids}
        fin = min(b, datetime.now(UTC).replace(minute=0, second=0, microsecond=0))
        while a < fin:
            local = a.astimezone(PARIS)
            h, n = local.hour, local.date().toordinal()
            kwh = {"cumulus": {22: 0.8, 23: 0.7, 0: 0.3 + n % 3 / 10}.get(h, 0.0),
                   "lave_linge": {10: 0.7, 11: 0.2}.get(h, 0.0) if n % 3 == 0 else 0.0,
                   "seche_linge": {13: 0.8, 14: 0.4}.get(h, 0.0) if n % 6 == 0 else 0.0,
                   "refrigerateur": 0.03 + (h + n) % 4 / 100, "box": 0.012,
                   "television": 0.11 if 18 <= h < 23 else 0.001, "eclairage": 0.0, "ventilateur": 0.0}
            for i in ids:
                if i == PANNEAUX_DEMO:
                    out[i].append((a, soleil_demo(a)))
                    continue
                out[i].append((a, kwh[i.removeprefix("sensor.demo_").removesuffix("_energy")]))
            a += timedelta(hours=1)
        return out

    async def panneaux(self) -> list[str]:
        return [PANNEAUX_DEMO] if os.environ.get("LINKY_TIC_DEMO_SOLAIRE") else []

    async def heure_entamee(self, ids, maintenant) -> dict:
        return {}

    async def historique(self, ids, a, b) -> dict:
        return {}

    async def abonner_etats(self, rappel) -> None:
        pass

    async def ecrire_etat(self, entite, etat, attributs) -> None:
        pass

    async def supprimer_etat(self, entite) -> None:
        pass

    async def importer_statistiques(self, meta, lignes) -> None:
        pass


def config_demo(cfg: Config | None = None) -> Config:
    """Configuration du mode démo : entités par défaut, rien n'est publié dans Home Assistant."""
    cfg = cfg or Config()
    cfg.publier_capteur = False
    cfg.publier_statistiques = False
    cfg.puissance_souscrite_kva = PUISSANCE_DEMO
    cfg.rte_tempo = False  # le calendrier est fictif : pas de couleur réelle de RTE
    cfg.mode_demo = True
    cfg.page_appareils = True
    return cfg


async def preparer(service, jours: int = 400) -> None:
    """Remplit la base de démo : données fictives, offre EDF Tempo du catalogue, mensualités."""
    await service.lire_etats_initiaux()
    service.noter("Mode démo : génération d'un an de données fictives…")
    fin = datetime.now(UTC).replace(minute=0 if datetime.now(UTC).minute < 30 else 30, second=0, microsecond=0)
    option = getattr(service.ha, "option", "TEMPO")
    d = donnees_demo(fin, jours, option=option)
    await service.importer_donnees_edf(d, attendre=True)
    offre, type_ = {"TEMPO": ("Tempo", "TEMPO"), "BASE": ("Tarif Bleu", "BASE"), "HC": ("Tarif Bleu", "HC_HP")}[option]
    try:
        await service.appliquer_contrat("EDF", offre, type_, PUISSANCE_DEMO, remplacer=True)
    except ValueError as e:
        service.noter(f"Mode démo : offre EDF Tempo introuvable dans le catalogue ({e})", "warning")
    premier = min(d.index)
    debut = date(premier.year if premier.month >= 11 else premier.year - 1, 11, 1)
    for k, montant in enumerate((95.0, 105.0)):
        await service.base.enregistrer_contrat(Contrat(date(debut.year + k, 11, 1), montant, 0.0))
        await service.base.enregistrer_contrat(Contrat(date(debut.year + k + 1, 10, 1), 0.0, 0.0))
    await service.enregistrer_logement({"surface": 110, "personnes": 3, "chauffage": "electrique", "appoint": "buches",
                                        "eau": "cumulus", "quantites": {"buches": 2}})
    if os.environ.get("LINKY_TIC_DEMO_SOLAIRE"):
        await preparer_solaire(service, min(d.index), fin)
    await service.recalculer_tout()
    service.noter("Mode démo prêt : toutes les données sont fictives")


def soleil_demo(t: datetime, graine: int = 62) -> float:
    """kWh produits pendant l'heure `t` par des panneaux fictifs de 3 kWc, les mêmes à chaque appel."""
    local = t.astimezone(PARIS)
    nuages = random.Random(graine * 1_000_000 + local.date().toordinal()).uniform(0.15, 1.0)
    duree = 12 + 4 * math.sin(2 * math.pi * (local.timetuple().tm_yday - 80) / 365)  # 8 h l'hiver, 16 h l'été
    x = (local.hour + 0.5 - (13.5 - duree / 2)) / duree
    return 3.0 * 0.7 * math.sin(math.pi * x) * nuages if 0 < x < 1 else 0.0


async def preparer_solaire(service, premier: date, fin: datetime) -> None:
    """Export fictif : index d'injection EAIT heure par heure. Contrat OA, sauf LINKY_TIC_DEMO_SOLAIRE=autoconso."""
    t = datetime.combine(premier, time(0), PARIS).astimezone(UTC)
    index, points = 1000.0, [(t, 1000.0)]
    while t + timedelta(hours=1) <= fin:
        index += max(0.0, soleil_demo(t) - 0.6)  # la maison prend les 600 premiers watts, le reste part sur le réseau
        t += timedelta(hours=1)
        points.append((t, round(index, 3)))
    await service.base.ajouter_releves("eait", points, "demo")
    if os.environ.get("LINKY_TIC_DEMO_SOLAIRE") == "autoconso":
        return
    debut = date(premier.year, 7, 15) if premier >= date(premier.year, 7, 15) else date(premier.year - 1, 7, 15)
    await service.enregistrer_contrat_rachat({"mise_en_service": debut.isoformat(), "tarifs": [
        {"debut": debut.isoformat(), "prix": 0.1300}, {"debut": date(debut.year + 1, 7, 15).isoformat(), "prix": 0.1269},
        {"debut": date(debut.year + 2, 7, 15).isoformat(), "prix": 0.0400}]})


async def principal_pc() -> None:  # pragma: no cover (lancement manuel)
    """Démo sur un PC : PostgreSQL portable, interface sur http://localhost:8099."""
    from aiohttp import web

    from .db import Base
    from .service import Service
    from .web import application

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s : %(message)s")
    dsn = os.environ.get("LINKY_TIC_DEMO_DSN")
    serveur = None
    if not dsn:
        try:
            import pgserver
        except ImportError:
            raise SystemExit("PostgreSQL portable absent : pip install pgserver (ou LINKY_TIC_DEMO_DSN=postgresql://…)") from None
        # pg_dump et psql de PostgreSQL portable, pour l'export et la restauration de la base
        os.environ.setdefault("LINKY_TIC_PG_BIN", os.path.join(os.path.dirname(pgserver.__file__), "pginstall", "bin"))
        # Dossier neuf à chaque lancement (les données sont régénérées), supprimé à l'arrêt
        serveur = pgserver.get_server(tempfile.mkdtemp(prefix="linky_tic_demo_"), cleanup_mode="delete")
        serveur.psql("CREATE DATABASE linky_tic_demo;")
        dsn = serveur.get_uri("linky_tic_demo")
    cfg = config_demo()
    cfg.dsn = dsn  # export et restauration de la base
    cfg.cache_catalogue = ""
    cfg.dossier_sauvegardes = os.path.join(tempfile.gettempdir(), "linky_tic_demo_sauvegardes")
    base = await Base.ouvrir(dsn)
    couleurs = calendrier_tempo(date.today() - timedelta(days=420), date.today() + timedelta(days=2))
    # LINKY_TIC_DEMO_OPTION=BASE ou HC : compteur fictif dans une autre option que Tempo
    service = Service(cfg, base, HADemo(couleurs, os.environ.get("LINKY_TIC_DEMO_OPTION", "TEMPO").upper()))
    runner = web.AppRunner(application(service))
    await runner.setup()
    port = int(os.environ.get("PORT_WEB", "8099"))
    await web.TCPSite(runner, "127.0.0.1", port).start()
    await service.ha.connecter()
    await preparer(service)
    print(f"Démo prête : http://localhost:{port}  (Ctrl+C pour arrêter)", flush=True)
    asyncio.create_task(service.boucle_signaux())
    asyncio.create_task(service.boucle_firmware())
    try:
        await asyncio.Event().wait()
    finally:
        await base.fermer()
        if serveur:
            serveur.cleanup()


if __name__ == "__main__":  # pragma: no cover
    import sys

    if sys.platform == "win32":  # client MQTT (paho) : boucle « selector » sous Windows
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(principal_pc())
