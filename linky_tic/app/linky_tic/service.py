"""Orchestration : import de l'historique, temps réel, calcul périodique, publication vers Home Assistant."""

from __future__ import annotations

import asyncio
from collections import Counter, defaultdict, deque
import json
import os
import re
import logging
import secrets
import time
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

import aiohttp

from . import __version__
from .config import AVEC_STATISTIQUES, NUMERIQUES, TEXTES, Config
from .db import Base
from .decoupage import bornes_jour, jour_local, nettoyer
from .ha import ClientHA, ErreurHA
from .historique import (etats_avec_restauration, facteur_unite, nombre, releves_historique, releves_statistiques,
                         sans_ephemeres)
from . import exports as exp
from . import firmware as fw
from . import import_edf
from . import import_enedis
from . import import_med
from . import production as prod
from . import appareils as ap
from . import solaire as sol
from . import comparatif as cmp
from . import mqtt_export as mq
from . import notifications as nt
from . import source_mqtt as smq
from . import puissance as pu
from . import rte
from . import signaux as sg
from . import logement as lg
from . import sauvegarde as sv
from .masque import Masque
from . import versions
from .catalogue_offres import valider
from .format_carte import attributs_jour, construire_attributs, periodes_en_cours
from .mensuel import abonnement_du, ajouter_mois, bilan_mois, bilan_periode, contrat_du
from .moteur import DemiHeure, Donnees, Jour, calculer
from .catalogue_offres import reunir
from .offres import Catalogue, catalogue_valide
from .prix import LignePrix
from . import capteurs as cap
from . import teleinfo as ti
from .stge import couleur_demain, decoder_stge
from .tarifs import (COULEUR_EN, COULEURS, INDEX_PAR_OPTION, PARIS, TARIFS, jour_tempo, lire_ltarf,
                     option_depuis_ngtf, pres_du_changement_de_jour)

log = logging.getLogger(__name__)

ORIGINE_STATISTIQUES = datetime(2015, 1, 1, tzinfo=UTC)
RETENTION_HISTORIQUE = timedelta(days=30)  # le recorder garde 10 jours par défaut : on demande large
CYCLE = 300  # secondes
# Puissance instantanée figée : rien n'a bougé pendant cette durée, malgré au moins cette consommation
FIGEE_DUREE, FIGEE_KWH = timedelta(hours=3), 1.0
ATTENTE_PRET = 120  # secondes laissées à la lecture du compteur avant le premier export MQTT
DOUBLON_OUBLI = timedelta(minutes=20)  # l'autre add-on n'a plus rien publié depuis : avertissement retiré
NOMS_COULEURS = {"BLEU": "bleu", "BLANC": "blanc", "ROUGE": "rouge"}


DECOUVERTE_RAPPEL = timedelta(hours=1)  # découverte MQTT republiée au moins à ce rythme, même inchangée
DELAI_RETRAIT_MQTT = 3  # secondes
FILTRE_COMPTEUR = 0.008  # part de la nouvelle valeur, chaque seconde, dans la puissance lissée par le Linky
TIC_SILENCE = nt.TIC_SILENCE


def maintenant() -> datetime:
    return datetime.now(UTC)


def message_jour_ou_vide(r) -> dict[str, Any] | None:
    from .mqtt_export import message_jour

    return message_jour(r) if r else None


LIBELLES_OPTION = {"TEMPO": "Tempo", "HC": "heures creuses (HC/HP)", "BASE": "base"}


def aujourd_hui() -> date:
    return datetime.now(PARIS).date()


class Service:
    def __init__(self, cfg: Config, base: Base, ha: ClientHA, masque: Masque | None = None):
        self.cfg = cfg
        self.base = base
        self.ha = ha
        self.masque = masque or Masque()  # numéro factice à la place du PRM dans les journaux
        self.prm = (not cfg.mode_demo and cfg.prm) or None  # saisi à la main : prioritaire sur la TIC
        self.puissance_kva: float | None = cfg.puissance_souscrite_kva
        self.triphase_detecte = False
        self.instantane: dict[str, Any] = {}
        self.derniere_tic: datetime | None = None  # dernière valeur valide reçue du ZLinky
        self._etats_lus = False  # états de Home Assistant lus au moins une fois
        self.journal: list[dict[str, str]] = []
        self._verrou_destinations = asyncio.Lock()
        self._verrou_envoi = asyncio.Lock()
        self.import_en_cours = False
        self._verrou_calcul = asyncio.Lock()
        self._verrou_compteur = asyncio.Lock()  # compteur de la page Appareils : une seule remise à zéro à la fois
        self._demarrage = maintenant()
        self._aujourdhui_calcule: datetime | None = None  # dernier recalcul à la demande de la journée en cours
        self._grandeur_de = cfg.grandeur_de()
        self.quotidien_edf: dict = {}
        self.rte_couleurs: dict[date, str] = {}
        self.signaux: dict[str, dict[str, Any]] = {}
        self._comparatif_cache: tuple[datetime, dict] | None = None
        self._production_cache: tuple[datetime, dict] | None = None
        # Production des panneaux déjà lue dans Home Assistant : compteurs, date de la lecture complète, kWh par heure
        self._panneaux: tuple[list[str], datetime | None, dict[datetime, float]] = ([], None, {})
        self._panneaux_muets = False
        self._sauts_signales: set[tuple[str, datetime]] = set()
        self._panneaux_etat = "attente"  # lus, aucun, attente (Home Assistant pas encore connecté) ou erreur
        self._repere_puissance: tuple[str | None, datetime, dict[str, float]] | None = None  # changement de SINSTS, index d'alors
        self._max_instantane: tuple[date | None, float] = (None, 0.0)  # maximum du jour, sans SMAXSN
        # Puissance lissée comme dans le compteur : instant et valeur de la dernière puissance reçue, carré lissé
        self._filtre: tuple[datetime, float, float] | None = None
        self._unite_pref: str | None = None  # unité de PREF dans Home Assistant (kVA, ou A en mode historique)
        self._facteurs: dict[str, float] = {}  # unité des entités : index en Wh → ×0,001, puissance en kVA → ×1000
        self._contenu_cache: tuple[datetime, dict] | None = None  # partagé par l'export MQTT et les notifications
        self.source_etat: dict[str, Any] = {}  # source Zigbee2MQTT : connexion au broker
        self._option_detectee: str | None = None  # option lue dans NGTF (mémorisée en base)
        # Eco-Devices : grandeurs lues dans les attributs de l'entité de puissance, faute d'entité qui les donne
        self._par_teleinfo: set[str] = set()
        self._capteurs_dautrui: set[str] = set()  # entités du même nom fournies par une autre intégration
        self._capteurs_controle: datetime | None = None
        self._teleinfo_jour: date | None = None  # dernier jour Tempo dont la couleur a été notée
        self._teleinfo_demain: tuple[date, str | None] | None = None  # (jour Tempo de la lecture, couleur du suivant)
        self._rte_en_echec = False
        self._pret = asyncio.Event()  # compteur et relevés lus : avant, l'export MQTT partirait sans numéro de PRM
        self._reveil_cycle, self._reveil_mqtt = asyncio.Event(), asyncio.Event()  # publier sans attendre l'échéance
        self._tache_reveil: asyncio.Task | None = None
        self._verrou_export = asyncio.Lock()
        self._mqtt_envoyes: deque[str] = deque(maxlen=20)  # dates des « etat » publiés par cet add-on
        self._mqtt_vu: str | None = None  # date du dernier « etat » lu sur le broker
        self._mqtt_cible: tuple | None = None
        self._mqtt_doublon: dict[str, Any] | None = None  # autre Linky TIC qui publie le même compteur
        self.versions_publiees: list[str] = []
        self.firmware: int | None = 17 if cfg.mode_demo else None  # version du ZLinky (fictive en démo)
        self.firmwares_publies: list[int] = []
        self.catalogue = Catalogue(Path(cfg.cache_catalogue) if cfg.cache_catalogue else None)

    # ------------------------------------------------------------------ option tarifaire du compteur

    @property
    def option(self) -> str:
        """TEMPO, HC ou BASE : forcée dans les options, sinon lue dans NGTF ; Tempo tant qu'elle est inconnue."""
        if self.cfg.option_tarifaire in INDEX_PAR_OPTION:
            return self.cfg.option_tarifaire
        return self._option_detectee or "TEMPO"

    @property
    def option_connue(self) -> str | None:
        return self.cfg.option_tarifaire if self.cfg.option_tarifaire in INDEX_PAR_OPTION else self._option_detectee

    @property
    def tempo(self) -> bool:
        return self.option == "TEMPO"

    @property
    def correspondance(self) -> dict[str, tuple[str, str]]:
        return self.cfg.correspondance if self.tempo else INDEX_PAR_OPTION[self.option]

    async def charger_option(self) -> None:
        self._option_detectee = (await self.base.lire_etat("option_tarifaire")) or self._option_detectee

    async def noter_ngtf(self, ngtf: Any) -> None:
        """NGTF reçu : une nouvelle option (changement d'offre, première lecture) relance le calcul de l'historique."""
        o = option_depuis_ngtf(ngtf)
        if not o or o == self._option_detectee:
            return
        ancienne = self.option
        self._option_detectee = o
        await self.base.ecrire_etat("option_tarifaire", o)
        if self.option != ancienne:
            self.noter(f"Option du compteur : {LIBELLES_OPTION[self.option]} (NGTF « {ngtf} ») : recalcul de l'historique")
            await self.base.ecrire_etat("statistiques_jusqua", "")  # séries Énergie renommées : tout renvoyer
            asyncio.create_task(self.recalculer_tout())

    def redemarrer(self) -> None:
        """Hors Home Assistant OS : quitter dans une seconde, systemd relance Linky TIC avec les nouveaux réglages."""
        asyncio.get_running_loop().call_later(1.0, os._exit, 0)

    @property
    def prm(self) -> str | None:
        return self._prm

    @prm.setter
    def prm(self, valeur: str | None) -> None:
        self._prm = valeur
        self.masque.ajouter(valeur)

    # ------------------------------------------------------------------ journal pour l'interface

    def noter(self, message: str, niveau: str = "info") -> None:
        getattr(log, niveau if niveau != "erreur" else "error")(message)
        self.journal.append({"instant": maintenant().isoformat(), "niveau": niveau, "message": self.masque(message)})
        del self.journal[:-200]

    # ------------------------------------------------------------------ démarrage

    async def reconstruire_couleurs(self, depuis: date | None = None) -> int:
        """Couleurs du compteur recalculées depuis tous les STGE et LTARF enregistrés : pour chaque jour Tempo, la
        couleur la plus souvent lue (couleur du jour, sinon couleur annoncée la veille, sinon LTARF), hors des
        minutes autour de 6 h. Une valeur isolée (périmée, ou lue juste au changement de jour) ne l'emporte plus ; à
        égalité, la dernière lue l'emporte.
        Retour : nombre de jours dont la couleur change."""
        jour: dict[date, Counter] = defaultdict(Counter)
        veille: dict[date, Counter] = defaultdict(Counter)
        ltarf: dict[date, Counter] = defaultdict(Counter)
        derniere: dict[tuple[str, date], str] = {}
        a_partir = bornes_jour(depuis - timedelta(days=1))[0] if depuis else None
        for instant, v in sans_ephemeres(await self.base.textes("stge", a_partir)):
            if pres_du_changement_de_jour(instant):
                continue
            s = decoder_stge(v)
            if not s:
                continue
            jt = jour_tempo(instant)
            if s.couleur_jour:
                jour[jt][s.couleur_jour] += 1
                derniere["jour", jt] = s.couleur_jour
            if s.couleur_demain:
                veille[jt + timedelta(days=1)][s.couleur_demain] += 1
                derniere["veille", jt + timedelta(days=1)] = s.couleur_demain
        for instant, v in sans_ephemeres(await self.base.textes("ltarf", a_partir)):
            ct = lire_ltarf(v)
            if ct and not pres_du_changement_de_jour(instant):
                ltarf[jour_tempo(instant)][ct[0]] += 1
                derniere["ltarf", jour_tempo(instant)] = ct[0]
        nouvelles: dict[date, tuple[str, str]] = {}
        for j in set(jour) | set(veille) | set(ltarf):
            if depuis and j < depuis:
                continue
            nom, votes = next((n, d[j]) for n, d in (("jour", jour), ("veille", veille), ("ltarf", ltarf)) if d[j])
            gagnante = max(votes, key=lambda c: (votes[c], c == derniere[nom, j]))
            nouvelles[j] = (gagnante, "ltarf" if nom == "ltarf" else "stge")
        if not nouvelles:
            return 0
        avant = await self.base.couleurs(min(nouvelles), max(nouvelles))
        await self.base.remplacer_couleurs_relevees(nouvelles)
        apres = await self.base.couleurs(min(nouvelles), max(nouvelles))
        return sum(1 for j in apres if (avant.get(j) or (None,))[0] != apres[j][0])

    async def reparer_couleurs_une_fois(self) -> None:
        """0.9.1 : couleurs fausses au changement de jour (valeur de 5 h 59 rangée la veille) corrigées une fois."""
        if await self.base.lire_etat("couleurs_reconstruites"):
            return
        try:
            n = await self.reconstruire_couleurs()
        except Exception as e:  # noqa: BLE001
            self.noter(f"Recalcul des couleurs Tempo impossible : {e}", "warning")
            log.exception("couleurs")
            return
        await self.base.ecrire_etat("couleurs_reconstruites", maintenant().isoformat())
        if n:
            self.noter(f"Couleurs Tempo relues sur le compteur : {n} jour(s) corrigé(s), recalcul de l'historique")
            asyncio.create_task(self.recalculer_tout())

    async def demarrer(self) -> None:
        self.catalogue.appliquer_locales(await self.base.lire_etat("contributions_locales", []) or [])
        await self.lire_etats_initiaux()
        await self.initialiser_grille()
        await self.importer()
        await self.reparer_couleurs_une_fois()
        await self.ha.abonner_etats(self.sur_changement)
        self.noter("Suivi en temps réel des entités du ZLinky démarré")
        if self._tache_reveil:
            self._tache_reveil.cancel()
        self._tache_reveil = asyncio.create_task(self._publier_sans_attendre())

    async def _publier_sans_attendre(self) -> None:
        """Après le rattrapage : publie tout de suite, au lieu d'attendre le prochain cycle de 5 minutes. Si Home Assistant
        démarre encore, attend qu'il ait fini (5 minutes au plus), sinon il manquerait les messages."""
        for _ in range(60):
            try:
                if await self._ha_demarre():
                    break
            except Exception:  # noqa: BLE001 (connexion perdue entre-temps)
                log.debug("démarrage de Home Assistant", exc_info=True)
            await asyncio.sleep(5)
        self._signaler_pret()

    def _signaler_pret(self) -> None:
        self._contenu_cache = None
        self._reveil_cycle.set()
        if self._pret.is_set():
            self._reveil_mqtt.set()
        self._pret.set()

    @staticmethod
    async def _pause(reveil: asyncio.Event, secondes: float) -> None:
        """Attend l'échéance, ou moins longtemps si une publication est demandée."""
        try:
            await asyncio.wait_for(reveil.wait(), secondes)
        except TimeoutError:
            pass
        reveil.clear()

    async def demarrer_source_mqtt(self) -> None:
        """Source Zigbee2MQTT : les valeurs arrivent par MQTT ; Home Assistant ne sert qu'aux publications."""
        self.catalogue.appliquer_locales(await self.base.lire_etat("contributions_locales", []) or [])
        await self.charger_option()
        await self.initialiser_grille()
        await self.reparer_couleurs_une_fois()
        src = self.cfg.source_mqtt
        if not src.hote:
            self.noter("Source MQTT : indiquez le broker de Zigbee2MQTT (option zlinky_mqtt_hote)", "erreur")
            return
        self.noter(f"Lecture du ZLinky dans Zigbee2MQTT : {src.topic} sur {src.hote}:{src.port}")

        def etat(ok: bool, erreur: str | None) -> None:
            if ok != self.source_etat.get("connecte"):
                self.noter("Broker du ZLinky connecté" if ok else f"Broker du ZLinky injoignable : {erreur}",
                           "info" if ok else "warning")
            self.source_etat = {"connecte": ok, "erreur": erreur}

        await smq.ecouter(src, self.sur_valeurs_mqtt, etat)

    def _noter_unite(self, g: str, unite: Any) -> None:
        f = facteur_unite(g, unite)
        if self._facteurs.get(g, 1.0) != f:
            self.noter(f"{g.upper()} publié en {unite} : converti automatiquement")
        self._facteurs[g] = f

    def num(self, g: str, valeur: Any) -> float | None:
        """Valeur numérique d'une grandeur, convertie dans l'unité attendue (kWh, VA, W)."""
        v = nombre(valeur)
        return None if v is None else v * self._facteurs.get(g, 1.0)

    @property
    def _prm_saisi(self) -> bool:
        return bool(self.cfg.prm) and not self.cfg.mode_demo

    def _detecter_triphase(self, etats: list[dict]) -> None:
        """Triphasé si l'entité de la phase 2, voisine de celles réglées, existe et a une valeur."""
        valeurs = {s["entity_id"]: nombre(s.get("state")) for s in etats}
        for g in ("sinsts", "smaxsn"):
            e = self.cfg.entite(g) or ""
            for phase2 in (re.sub(r"(sinsts|smaxsn)1?$", r"\g<1>2", e), f"{e}_ph_b"):
                if phase2 != e and valeurs.get(phase2):
                    self.triphase_detecte = True
        # Mode historique : ni SINSTS2 ni SMAXSN2, mais les intensités de la phase 2 (IINST2, IMAX2)
        if m := re.fullmatch(r"(.+_)(sinsts1?|papp|smaxsn1?|pmax)", self.cfg.entite("sinsts") or ""):
            if any(0 < (valeurs.get(m[1] + n) or 0) < 1000 for n in ("iinst2", "imax2", "irms2")):
                self.triphase_detecte = True
        if self.triphase_detecte and re.search(r"sinsts1$", self.cfg.entite("sinsts") or ""):
            self.noter("Compteur triphasé : entite_sinsts lit la phase 1 seulement. Choisissez l'entité SINSTS (total).")

    async def lire_etats_initiaux(self) -> None:
        puissance: dict | None = None
        etats = await self.ha.etats()
        self._detecter_triphase(etats)
        for s in etats:
            g = self._grandeur_de.get(s["entity_id"])
            if g:
                unite = (s.get("attributes") or {}).get("unit_of_measurement")
                self._noter_unite(g, unite)
                if g == "pref":
                    self._unite_pref = unite
                self.instantane[g] = {"etat": s["state"], "instant": s.get("last_changed")}
                self._noter_tic(s["state"], s.get("last_updated") or s.get("last_changed"))
                self._par_teleinfo.discard(g)
                if g == "sinsts":
                    puissance = s
        self._etats_lus = True
        await self.charger_option()
        await self.noter_ngtf(self.instantane.get("ngtf", {}).get("etat"))
        await self._noter_prm(self.instantane.get("prm", {}).get("etat"))
        await self._reprendre_prm()
        await self._maj_puissance()
        if puissance:
            await self._lire_teleinfo(puissance)
        self.noter(f"Compteur {self.prm or 'PRM inconnu'}, puissance souscrite {self.puissance_kva or '?'} kVA")

    async def _noter_prm(self, valeur: Any) -> bool:
        """Numéro lu sur le compteur, gardé en base pour les démarrages où l'entité n'est pas encore disponible."""
        prm = str(valeur or "").strip()
        if self._prm_saisi or not prm.isdigit() or prm == self.prm:
            return False
        self.prm = prm
        await self.base.ecrire_etat("prm_connu", prm)
        return True

    async def _reprendre_prm(self) -> None:
        """Entité indisponible au démarrage : dernier numéro connu, sinon les données partiraient sans numéro."""
        if not self.prm:
            self.prm = await self.base.lire_etat("prm_connu")

    async def _maj_puissance(self) -> None:
        """Puissance souscrite : option de l'add-on, sinon valeur du compteur, convertie si elle est en ampères."""
        lue = nombre((self.instantane.get("pref") or {}).get("etat"))
        if self.cfg.puissance_souscrite_kva is not None or not lue:
            return
        choix = (await self.reglages()).get("compteur") or "auto"
        tri = {"mono": False, "tri": True}.get(choix, True if self.triphase_detecte else None)
        kva = pu.souscrite_kva(lue, self._unite_pref, tri)
        if kva != lue and kva != self.puissance_kva:
            self.noter(f"Puissance souscrite lue en ampères ({lue:g} A) : {kva:g} kVA")
        self.puissance_kva = kva

    async def initialiser_grille(self) -> None:
        """Première installation : pas de grille tant qu'aucune offre n'est choisie."""
        if (await self.base.grille()).vide():
            self.noter("Aucune grille de prix : choisissez votre offre dans Budget › Mon offre pour calculer les coûts",
                       "warning")

    # ------------------------------------------------------------------ import de l'historique de HA

    async def importer(self, complet: bool = False) -> None:
        """Premier démarrage : tout l'historique de HA. Ensuite : rattrapage depuis le dernier relevé."""
        self.import_en_cours = True
        try:
            initial = complet or not await self.base.lire_etat("import_initial")
            fin = maintenant()
            if initial:
                debut_stats = ORIGINE_STATISTIQUES
                debut_hist = fin - RETENTION_HISTORIQUE
                self.noter("Import initial de l'historique de Home Assistant…")
            else:
                derniers = [r[0] for g in ("easf01", "east") if (r := await self.base.dernier_releve(g))]
                depuis = min(derniers) if derniers else fin - RETENTION_HISTORIQUE
                debut_stats = depuis - timedelta(hours=2)
                debut_hist = max(depuis - timedelta(hours=2), fin - RETENTION_HISTORIQUE)
                self.noter(f"Rattrapage depuis le {depuis.astimezone(PARIS):%d/%m/%Y %H:%M}")
            n_stats = await self._importer_statistiques(debut_stats, fin)
            n_hist = await self._importer_historique(debut_hist, fin)
            premier = await self._premier_jour()
            if premier is None:
                self.noter("Aucun relevé d'index : vérifiez les entités dans la configuration", "warning")
                return
            debut_calcul = premier if initial else max(premier, debut_stats.astimezone(PARIS).date() - timedelta(days=1))
            await self.recalculer(debut_calcul, aujourd_hui())
            if initial:
                await self.base.ecrire_etat("import_initial", {"le": fin.isoformat(), "statistiques": n_stats, "historique": n_hist})
                # Statistiques Énergie : tout renvoyer, les cumuls ont pu changer
                await self.base.ecrire_etat("statistiques_jusqua", "")
            self.noter(f"Import terminé : {n_stats} relevés horaires, {n_hist} relevés détaillés")
        finally:
            self.import_en_cours = False

    async def _premier_jour(self) -> date | None:
        a, _ = await self.base.bornes_releves("easf01")
        if a is None:
            for g in self.correspondance:
                a, _ = await self.base.bornes_releves(g)
                if a:
                    break
        return a.astimezone(PARIS).date() if a else None

    async def _importer_statistiques(self, debut: datetime, fin: datetime) -> int:
        ids = {e: g for g in AVEC_STATISTIQUES if (e := self.cfg.entite(g))}
        total = 0
        t = debut
        while t < fin:
            t2 = min(fin, t + timedelta(days=90))
            res = await self.ha.statistiques(list(ids), t, t2, "hour")
            for eid, lignes in res.items():
                if eid in ids:
                    total += await self.base.ajouter_releves(ids[eid], releves_statistiques(lignes), "statistiques")
            t = t2
        return total

    async def _importer_historique(self, debut: datetime, fin: datetime) -> int:
        ids = {e: g for g in NUMERIQUES + TEXTES if (e := self.cfg.entite(g))}
        total = 0
        t = debut
        while t < fin:
            t2 = min(fin, t + timedelta(days=2))
            res = await self.ha.historique(list(ids), t, t2)
            for eid, entrees in res.items():
                g = ids.get(eid)
                if g in NUMERIQUES:
                    f = self._facteurs.get(g, 1.0)  # unité actuelle de l'entité (l'historique est lu sans attributs)
                    total += await self.base.ajouter_releves(g, [(t, v * f) for t, v in releves_historique(entrees)], "historique")
                elif g in TEXTES:
                    e = etats_avec_restauration(entrees)
                    await self.base.ajouter_textes(g, [(t, v) for t, v, _ in e], "historique")
                    for instant, valeur, restauration in e:
                        if not restauration:
                            await self._couleurs_depuis_texte(g, instant, valeur)
            t = t2
        return total

    # ------------------------------------------------------------------ temps réel

    async def sur_changement(self, evenement: dict) -> None:
        d = evenement.get("data", {})
        g = self._grandeur_de.get(d.get("entity_id"))
        nouvel = d.get("new_state")
        if not g or not nouvel:
            return
        etat = nouvel.get("state")
        instant = datetime.fromisoformat(nouvel.get("last_changed") or nouvel.get("last_updated"))
        if "unit_of_measurement" in (nouvel.get("attributes") or {}):
            self._noter_unite(g, nouvel["attributes"]["unit_of_measurement"])
        self._noter_tic(etat, nouvel.get("last_updated") or nouvel.get("last_changed"))
        self._par_teleinfo.discard(g)
        if g == "prm" and await self._noter_prm(etat):
            self.noter(f"Compteur {self.prm}")
        await self._traiter_valeur(g, etat, instant, (d.get("old_state") or {}).get("state"))
        if g == "sinsts":
            await self._lire_teleinfo(nouvel)

    async def _lire_teleinfo(self, entite: dict) -> None:
        """Eco-Devices : tarif en cours, option, puissance souscrite et couleur de demain, lus dans les attributs de
        l'entité de puissance. Une entité dédiée qui donne une valeur (entite_ltarf…) reste prioritaire."""
        t = ti.lire(entite.get("attributes"))
        quand = entite.get("last_updated") or entite.get("last_changed")
        if not t:
            return
        instant = datetime.fromisoformat(quand) if quand else maintenant()
        jt = jour_tempo(instant)
        stable = not pres_du_changement_de_jour(instant)
        if stable:
            self._teleinfo_demain = (jt, t.demain)
        for g, v in (("ngtf", t.ngtf), ("pref", t.pref), ("ltarf", t.ltarf)):
            ancien = (self.instantane.get(g) or {}).get("etat")
            if v is None or (g not in self._par_teleinfo and ancien not in (None, "", "unknown", "unavailable")):
                continue
            self._par_teleinfo.add(g)
            # Le tarif change à 6 h, quand la couleur n'est pas encore sûre : il est noté une seconde fois dans la journée
            if ancien == v and not (g == "ltarf" and stable and self._teleinfo_jour != jt):
                continue
            await self._traiter_valeur(g, v, instant, "")
            if g == "ltarf" and stable:
                self._teleinfo_jour = jt

    async def sur_valeurs_mqtt(self, valeurs: dict[str, str]) -> None:
        """Message du ZLinky lu dans Zigbee2MQTT : seules les valeurs qui ont changé sont enregistrées (Zigbee2MQTT
        republie tout le message à chaque fois), comme Home Assistant ne signale que les changements d'état."""
        instant = maintenant()
        if valeurs.get("triphase") and not self.triphase_detecte:
            self.triphase_detecte = True
            await self._maj_puissance()
        self.firmware = fw.numero(valeurs.get("firmware")) or self.firmware
        for g, etat in valeurs.items():
            if g in ("triphase", "firmware"):
                continue
            if not self.cfg.entite(g) and g not in ("prm", "pref", "eait"):
                continue
            self._noter_tic(etat, instant.isoformat())
            ancien = (self.instantane.get(g) or {}).get("etat")
            if ancien is not None and str(ancien) == str(etat):
                continue
            if g == "prm" and await self._noter_prm(etat):
                self.noter(f"Compteur {self.prm} (Zigbee2MQTT)")
            # Zigbee2MQTT publie la valeur actuelle du compteur : la première aussi est fiable (pas de restauration)
            await self._traiter_valeur(g, etat, instant, ancien if ancien is not None else "")
        if not self._pret.is_set():  # premier message : le compteur est connu, les publications peuvent partir
            self._signaler_pret()

    async def _traiter_valeur(self, g: str, etat: Any, instant: datetime, ancien: Any) -> None:
        self.instantane[g] = {"etat": etat, "instant": instant.isoformat()}
        if g == "ngtf":
            await self.noter_ngtf(etat)
        if g in NUMERIQUES:
            v = self.num(g, etat)
            if v is not None:
                await self.base.ajouter_releves(g, [(instant, v)], "temps_reel")
        elif g in TEXTES and etat not in (None, "unknown", "unavailable"):
            await self.base.ajouter_textes(g, [(instant, str(etat))], "temps_reel")
            # Retour du ZLinky après « unavailable » : HA republie l'ancienne valeur, peut-être périmée
            if ancien not in ("unknown", "unavailable"):
                await self._couleurs_depuis_texte(g, instant, str(etat))
        elif g == "pref":
            await self._maj_puissance()
        elif g == "sinsts":
            await self._maximum_instantane(instant, self.num(g, etat))

    async def _maximum_instantane(self, instant: datetime, va: float | None) -> None:
        """Sans SMAXSN reçu ce jour (mode historique, entité absente, à 0 ou figée) : maximum suivi sur la puissance
        instantanée lissée comme dans le compteur, noté à chaque hausse. Approché : le ZLinky n'envoie pas une valeur
        par seconde."""
        va = self._lisser(instant, va)
        jour = jour_local(instant)
        recu = self.instantane.get("smaxsn") or {}
        if self.num("smaxsn", recu.get("etat")) and (
                self.triphase_detecte  # SMAXSN d'une phase, SINSTS du total : ne pas mélanger les deux
                or recu.get("instant") and jour_local(datetime.fromisoformat(recu["instant"])) == jour):
            return
        # Les deux premières minutes du jour sont ignorées par `pmax_du_jour`
        if not va or va <= 0 or instant < bornes_jour(jour)[0] + timedelta(minutes=2):
            return
        if self._max_instantane[0] != jour or va > self._max_instantane[1]:
            self._max_instantane = (jour, va)
            # Décalé d'un rien : un SMAXSN à 0 reçu au même instant occupe déjà la place
            await self.base.ajouter_releves("smaxsn", [(instant + timedelta(microseconds=1), va)], "instantanee")

    def _lisser(self, instant: datetime, va: float | None) -> float | None:
        """Puissance (VA, à la dizaine) en sortie du filtre qui sert au compteur pour SMAXSN et pour la coupure.

        Enedis-NOI-CPT_54E : chaque seconde, Y = B × S² + (1 − B) × Y, avec B = 0,008. Un pic bref compte donc peu.
        La dernière valeur reçue est supposée tenir jusqu'à la suivante ; après une absence, le filtre repart à zéro."""
        if va is None:
            self._filtre = None
            return None
        carre = va * va
        if self._filtre:
            avant, tenue, y = self._filtre
            reste = (1 - FILTRE_COMPTEUR) ** max(0.0, (instant - avant).total_seconds())
            carre = tenue * tenue + (y - tenue * tenue) * reste
        self._filtre = (instant, va, carre)
        return round(carre ** 0.5, -1)

    def _noter_tic(self, etat: Any, quand: str | None) -> None:
        if etat in (None, "unknown", "unavailable") or not quand:
            return
        try:
            t = datetime.fromisoformat(quand)
        except ValueError:
            return
        if self.derniere_tic is None or t > self.derniere_tic:
            self.derniere_tic = t

    def tic_en_ligne(self, silence: timedelta = TIC_SILENCE) -> bool:
        """Le ZLinky a envoyé une valeur valide récemment, et sa puissance instantanée n'est pas « indisponible »."""
        if self.cfg.mode_demo:  # ZLinky fictif : il n'envoie rien en continu, mais il n'est jamais « muet »
            return True
        sinsts = self.instantane.get("sinsts", {}).get("etat")
        if sinsts in ("unknown", "unavailable"):
            return False
        return self.derniere_tic is not None and maintenant() - self.derniere_tic <= silence

    def tic_probleme(self) -> str | None:
        """Rien reçu depuis le démarrage à cause d'un réglage, et non d'une panne du ZLinky : « entites » (aucune entité
        configurée n'existe dans Home Assistant) ou « topic » (broker connecté, mais aucun message du ZLinky)."""
        if self.cfg.mode_demo or self.derniere_tic is not None:
            return None
        if self.cfg.source == "mqtt":
            attente = maintenant() - self._demarrage < timedelta(minutes=2)
            return "topic" if (self.source_etat or {}).get("connecte") and not attente else None
        return "entites" if self._etats_lus and not self.instantane else None

    def puissance_figee(self) -> str | None:
        """Date du dernier changement de la puissance instantanée, si elle ne bouge plus alors que les index avancent :
        le ZLinky n'envoie plus cette valeur (rapports Zigbee perdus). None si tout va bien ou si le doute subsiste."""
        sinsts = self.instantane.get("sinsts") or {}
        kwh = {g: v for g in ("east", *self.correspondance) if (v := self.num(g, (self.instantane.get(g) or {}).get("etat"))) is not None}
        if self.cfg.mode_demo or self.num("sinsts", sinsts.get("etat")) is None:
            self._repere_puissance = None
            return None
        quand, r = sinsts.get("instant"), self._repere_puissance
        if r is None or r[0] != quand:
            self._repere_puissance = (quand, maintenant(), kwh)
            return None
        # EAST est le total des index : l'un ou l'autre suffit, et un index apparu depuis le repère ne compte pas
        hausse = {g: v - r[2][g] for g, v in kwh.items() if g in r[2]}
        consomme = max(hausse.pop("east", 0.0), sum(hausse.values()))
        return quand if maintenant() - r[1] >= FIGEE_DUREE and consomme >= FIGEE_KWH else None

    async def _couleurs_depuis_texte(self, g: str, instant: datetime, valeur: str) -> None:
        if pres_du_changement_de_jour(instant):
            return  # 5 h 50 – 6 h 10 : le compteur a peut-être déjà basculé sur le jour Tempo suivant
        jt = jour_tempo(instant)
        if g == "stge":
            s = decoder_stge(valeur)
            if s and s.couleur_jour:
                await self.base.noter_couleur(jt, s.couleur_jour, "stge")
            if s and s.couleur_demain:
                await self.base.noter_couleur(jt + timedelta(days=1), s.couleur_demain, "stge")
        elif g == "ltarf":
            ct = lire_ltarf(valeur)
            if ct:
                await self.base.noter_couleur(jt, ct[0], "ltarf")

    # ------------------------------------------------------------------ calcul

    async def recalculer(self, premier: date, dernier: date) -> None:
        async with self._verrou_calcul:
            grille = await self.base.grille()
            j = premier
            while j <= dernier:
                j2 = min(dernier, j + timedelta(days=30))
                d0, _ = bornes_jour(j - timedelta(days=1))
                _, d1 = bornes_jour(j2 + timedelta(days=1))
                correspondance = self.correspondance
                index = {
                    c: nettoyer(await self.base.releves(c, d0, d1))
                    for c in correspondance
                    if self.cfg.entite(c)
                }
                donnees = Donnees(
                    index=index,
                    correspondance=correspondance,
                    grille=grille,
                    couleurs={k: v for k, v in (await self.base.couleurs(j - timedelta(days=1), j2)).items()
                              if v[1] != "index"} if self.tempo else {},
                    tempo=self.tempo,
                    smaxsn=await self.base.releves("smaxsn", d0, d1),
                    smaxsn_veille=await self.base.releves("smaxsn_1", d0, d1 + timedelta(days=1)),
                    ccasn=await self.base.releves("ccasn", d0, d1),
                    puissance_souscrite_kva=self.puissance_kva,
                )
                res = calculer(donnees, j, j2)
                await self.base.enregistrer(res, self.puissance_kva)
                j = j2 + timedelta(days=1)

    async def recalculer_tout(self) -> None:
        premier = await self._premier_jour()
        if premier:
            self.noter("Recalcul de tout l'historique (grille de prix modifiée)…")
            await self.recalculer(premier, aujourd_hui())
            await self._remplir_journaliers()
            await self.publier()
            self.noter("Recalcul terminé")
        else:
            await self._remplir_journaliers()

    async def rafraichir_aujourdhui(self, intervalle: float = 60) -> None:
        """Journée en cours recalculée à la demande (tableau de bord en direct), au plus une fois par `intervalle`
        secondes ; rien pendant un import ou un autre calcul (le cycle de 5 minutes s'en charge)."""
        m = maintenant()
        if self._aujourdhui_calcule and (m - self._aujourdhui_calcule).total_seconds() < intervalle:
            return
        if self.import_en_cours or self._verrou_calcul.locked():
            return
        self._aujourdhui_calcule = m
        await self.recalculer(aujourd_hui(), aujourd_hui())

    async def cycle(self) -> None:
        self.puissance_figee()  # suivi régulier, même si personne ne regarde l'interface
        try:  # couleurs des derniers jours : vote majoritaire, une valeur périmée isolée ne l'emporte pas
            await self.reconstruire_couleurs(aujourd_hui() - timedelta(days=2))
        except Exception:  # noqa: BLE001
            log.debug("couleurs", exc_info=True)
        await self.recalculer(aujourd_hui() - timedelta(days=2), aujourd_hui())
        await self.publier()

    async def boucle(self) -> None:
        while True:
            try:
                if (self.ha.connecte.is_set() or self.cfg.source == "mqtt") and not self.import_en_cours:
                    await self.cycle()
            except Exception as e:  # noqa: BLE001
                self.noter(f"Erreur pendant le calcul périodique : {e}", "erreur")
                log.exception("cycle")
            await self._pause(self._reveil_cycle, CYCLE)

    # ------------------------------------------------------------------ import de l'historique EDF

    async def heures_creuses_edf(self) -> dict[str, Any]:
        """Heures creuses proposées pour l'import EDF d'un contrat HC/HP : dernières saisies, sinon celles du compteur.
        `a_refaire` : historique importé avant la 3.0.3, réparti de 22 h à 6 h quelles que soient les vraies heures."""
        if self.option != "HC":
            return {"utiles": False}
        saisies = await self.base.lire_etat("import_edf_hc")
        plages, detectees = await self._plages_hc(await self.base.lire_etat("comparatif", {}) or {})
        return {"utiles": True, "plages": plages, "avant": "", "change_le": None, **(saisies or {}), "detectees": detectees,
                "a_refaire": not saisies and await self.base.a_source("edf")}

    async def importer_edf(self, fichiers: dict[str, bytes], heures_creuses: dict[str, str] | None = None) -> dict:
        """Archive « Télécharger mes données » de l'espace client EDF : historique d'avant le ZLinky."""
        return await self.importer_donnees_edf(import_edf.lire(fichiers), heures_creuses=heures_creuses)

    async def importer_donnees_edf(self, d: import_edf.DonneesEdf, attendre: bool = False,
                                   heures_creuses: dict[str, str] | None = None) -> dict:
        """Courbe et index au format EDF (archive, ou données fictives du mode démo) → relevés, puis recalcul."""
        if not d.courbe and not d.index:
            raise ValueError("Aucun fichier EDF reconnu : déposez l'archive mes-donnees-elec-….zip, ou ses fichiers "
                             "mes-puissances-atteintes-30min-….csv et mes-index-elec-….csv")
        creuse, hc = import_edf.est_heure_creuse_tempo, None
        if self.option == "HC":  # lues avant toute suppression : une plage illisible laisse l'ancien import intact
            hc = heures_creuses or await self.heures_creuses_edf()
            hc = {"plages": hc.get("plages") or "", "avant": hc.get("avant") or "", "change_le": hc.get("change_le") or None}
            try:
                change_le = date.fromisoformat(hc["change_le"]) if hc["change_le"] else None
            except ValueError:
                raise ValueError("Date du changement d'heures creuses illisible") from None
            creuse = import_edf.heures_creuses_datees(hc["plages"], hc["avant"], change_le)
        self.quotidien_edf = d.quotidien  # pour le contrôle, une fois le recalcul terminé
        await self.base.supprimer_source("edf")  # réimport : les relevés EDF précédents sont remplacés
        cles = [c for c in self.correspondance if self.cfg.entite(c)]
        premiers = {c: await self.base.premier_releve(c, sauf_source="edf") for c in cles}
        if self.tempo:
            couleurs = import_edf.couleurs_depuis_index(d.index)
            index_edf = d.index
        else:
            # Base, HC/HP : pas de couleur (une seule « couleur » interne) ; heures creuses du contrat (`creuse`).
            # Les index journaliers du fichier EDF (colonnes Tempo) ne sont pas repris : la courbe suffit.
            couleurs = {jour_tempo(t): "BLEU" for t in d.courbe}
            index_edf = {}
        series, ecartees = import_edf.releves_synthetiques(d.courbe, couleurs, self.correspondance, premiers, index_edf, creuse)
        if hc:
            await self.base.ecrire_etat("import_edf_hc", hc)
        jours_courbe = import_edf.jours_courbe(d.courbe)
        avant = jours_courbe[0] if jours_courbe else max(d.index, default=aujourd_hui()) + timedelta(days=1)
        journaliers = import_edf.releves_index_journaliers(index_edf, self.correspondance, series, avant, premiers)
        n = 0
        for cle in cles:
            n += await self.base.ajouter_releves(cle, journaliers.get(cle, []) + series.get(cle, []), "edf")
        premier_ccasn = await self.base.premier_releve("ccasn", sauf_source="edf")
        points = import_edf.points_ccasn(d.courbe, premier_ccasn[0] if premier_ccasn else None)
        trous = []
        if premier_ccasn and d.courbe:  # après le premier relevé du compteur : seulement les demi-heures sans valeur
            reels = await self.base.releves("ccasn", premier_ccasn[0], max(d.courbe) + timedelta(hours=1))
            trous = import_edf.trous_ccasn(d.courbe, reels, premier_ccasn[0])
        n += await self.base.ajouter_releves("ccasn", points + trous, "edf")
        for j, c in (couleurs.items() if self.tempo else ()):
            await self.base.noter_couleur(j, c, "edf")
        tous = sorted(set(d.index) | set(jours_courbe))
        rapport = {
            "fichiers": d.fichiers, "releves": n, "demi_heures": len(d.courbe),
            "courbe": [jours_courbe[0], jours_courbe[-1]] if jours_courbe else None,
            "jours_index_seuls": len([j for j in d.index if j < avant]),
            "index": [min(d.index), max(d.index)] if d.index else None,
            "couleurs": import_edf.bilan_couleurs(couleurs), "ecartees": ecartees, "trous_combles": len(trous),
            "heures_creuses": hc,
            "raccord": min((r[0] for r in premiers.values() if r), default=None),
        }
        self.noter(f"Historique EDF importé : {n} relevés, courbe {len(d.courbe)} demi-heures, "
                   f"{len(couleurs)} couleurs de jours ; recalcul en cours")
        suite = self._apres_import_edf(tous[0] if tous else aujourd_hui(), d.pmax)
        if attendre:
            await suite
        else:
            asyncio.create_task(suite)
        return rapport

    async def importer_enedis(self, fichiers: dict[str, bytes], attendre: bool = False) -> dict:
        """Fichiers journaliers du site Enedis (.xlsx ou .csv) : consommation et production d'avant le ZLinky.

        Sans heure ni tarif, la consommation n'est reprise qu'en option base (un seul index) ; la production
        (index d'injection EAIT) l'est dans toutes les options. Les index sont reconstitués à minuit, à rebours depuis
        le premier relevé du ZLinky (ou de l'import EDF), qui n'est jamais remplacé."""
        d = import_enedis.lire(fichiers)
        if not d.consommation and not d.production:
            raise ValueError("Aucune donnée journalière reconnue : déposez le fichier .xlsx téléchargé sur le site "
                             "d'Enedis (ou un onglet enregistré en CSV, avec une ligne « jj/mm/aaaa;valeur » par jour)")
        await self.base.supprimer_source("enedis")  # réimport : les relevés Enedis précédents sont remplacés
        rapport: dict[str, Any] = {"fichiers": d.fichiers, "avertissements": list(d.avertissements), "option_fichier": d.option}
        premier_jour = None
        for genre, energie, grandeur in (("consommation", d.consommation, "easf01"), ("production", d.production, "eait")):
            if not energie:
                continue
            if genre == "consommation" and self.option != "BASE":
                rapport["avertissements"].append(
                    "Consommation non reprise : sans heure ni tarif, le fichier journalier d'Enedis ne peut être réparti "
                    f"entre HC et HP ou entre couleurs (compteur en option {LIBELLES_OPTION[self.option]}). "
                    "Importez plutôt l'archive EDF, qui contient la courbe à la demi-heure.")
                continue
            reel = await self.base.premier_releve(grandeur, sauf_source="enedis")
            ancre = (jour_local(reel[0]), reel[1]) if reel else None
            releves, ecartes = import_enedis.releves_depuis_journalier(energie, ancre)
            points = [(bornes_jour(j)[0], v) for j, v in releves]
            if reel:  # le relevé réel reste le premier point de son jour : pas de doublon à minuit
                points = [p for p in points if p[0] < reel[0]]
            n = await self.base.ajouter_releves(grandeur, points, "enedis")
            jours = [j for j, _ in releves]
            rapport[genre] = {"jours_fichier": len(energie), "jours_repris": max(0, len(jours) - 1), "releves": n,
                              "du": min(jours) if jours else None, "au": max(jours) if jours else None,
                              "ecartes": ecartes, "raccord": reel[0] if reel else None}
            if jours:
                premier_jour = min(premier_jour or jours[0], jours[0])
        if premier_jour is None:
            raise ValueError(" ".join(rapport["avertissements"]) or "Aucun jour repris")
        self.noter(f"Historique Enedis importé ({', '.join(k for k in ('consommation', 'production') if k in rapport)}) ; recalcul en cours")
        suite = self._apres_import_edf(premier_jour, {}, "Historique Enedis")
        if attendre:
            await suite
        else:
            asyncio.create_task(suite)
        return rapport

    async def _apres_import_edf(self, premier: date, pmax: dict, libelle: str = "Historique EDF") -> None:
        self.import_en_cours = True
        self._production_cache = None  # production injectée importée : bilan à refaire
        try:
            await self.recalculer(premier, aujourd_hui())
            await self._remplir_journaliers()
            await self.base.completer_pmax(pmax)
            # Les cumuls changent : statistiques Énergie et exports renvoyés depuis l'origine
            await self.base.ecrire_etat("statistiques_jusqua", "")
            etats = await self.etat_exports()
            for e in etats.values():
                e["historique_envoye"] = False
            await self.base.ecrire_etat("exports_etat", etats)
            await self.publier()
            self.noter(f"{libelle} : recalcul terminé")
        except Exception as e:  # noqa: BLE001
            self.noter(f"{libelle} : échec du recalcul ({e})", "erreur")
            log.exception("import EDF")
        finally:
            self.import_en_cours = False

    async def importer_med(self, source: str | Path, attendre: bool = False) -> dict:
        """Totaux journaliers de MyElectricalData (texte copié, ou chemin de sa base ou de sa sauvegarde) : ils remplissent les jours sans aucune mesure.

        Sans heure ni tarif : en option Base, la répartition et le coût sont connus ; en HC/HP et en Tempo, seul le total
        du jour l'est. Les jours calculés d'après des relevés sont seulement comparés, jamais modifiés."""
        if isinstance(source, Path):
            d = await asyncio.to_thread(import_med.lire_fichier, source, aujourd_hui(), self.prm)
        else:
            d = import_med.lire(source, aujourd_hui())
        await self.base.noter_journaliers(d.jours)
        await self._remplir_journaliers()
        lignes = {r["jour"]: r for r in await self.base.jours(min(d.jours), max(d.jours))}
        repris = [j for j in d.jours if lignes.get(j, {}).get("source_total") == "med"]
        mesures = [j for j in d.jours if j in lignes and j not in set(repris) and lignes[j]["complet"]]
        ecarts = {j: d.jours[j] - lignes[j]["total_kwh"] for j in mesures}
        rapport = {
            "jours_lus": len(d.jours), "du": min(d.jours), "au": max(d.jours), "jours_repris": len(repris),
            "ecartes": d.ecartes, "jours_mesures": len(d.jours) - len(repris), "jours_compares": len(mesures), "ecart_kwh": round(sum(ecarts.values()), 1),
            "jours_ecart": sum(1 for e in ecarts.values() if abs(e) > 1),
            "repartition": self.option == "BASE", "sans_prix": sum(1 for j in repris if lignes[j]["cout"] is None),
        }
        self.noter(f"Historique MyElectricalData : {len(repris)} jours repris sur {len(d.jours)}, "
                   f"{len(d.jours) - len(repris)} déjà mesurés (non modifiés)")
        await self._apres_journaliers(attendre)
        return rapport

    async def oublier_med(self, annee: int | None = None, attendre: bool = False) -> None:
        """Retire les totaux importés de MyElectricalData, tous ou ceux d'une année ; les jours mesurés ne changent pas."""
        await self.base.oublier_journaliers(annee)
        await self._remplir_journaliers()
        self.noter(f"Historique MyElectricalData retiré{f' : année {annee}' if annee else ''}")
        await self._apres_journaliers(attendre)

    async def bilan_med(self) -> dict | None:
        jours = await self.base.journaliers()
        return {"jours": len(jours), "du": min(jours), "au": max(jours),
                "annees": dict(sorted(Counter(j.year for j in jours).items(), reverse=True))} if jours else None

    async def _remplir_journaliers(self) -> None:
        """Jours sans mesure ← totaux importés ; totaux saisis à la main remis au prix de la grille."""
        await self.base.remplir_jours(await self._lignes_totaux(await self.base.journaliers()))
        await self.base.fixer_totaux(await self._lignes_totaux(await self.base.totaux_manuels()))

    async def _lignes_totaux(self, jours: dict[date, float]) -> list[tuple[date, float, dict | None, float | None]]:
        """Répartition et coût d'un total du jour : connus en option Base seulement (un seul tarif)."""
        grille = await self.base.grille()
        couleur, tarif = INDEX_PAR_OPTION["BASE"]["easf01"]
        lignes = []
        for j, kwh in jours.items():
            prix = grille.prix(j, couleur, tarif) if self.option == "BASE" else None
            lignes.append((j, kwh, {couleur: {tarif: kwh}} if self.option == "BASE" else None,
                           None if prix is None else round(kwh * prix, 4)))
        return lignes

    async def _apres_journaliers(self, attendre: bool) -> None:
        """Exports à renvoyer depuis le début, puis publication."""
        etats = await self.etat_exports()
        for e in etats.values():
            e["historique_envoye"] = False
        await self.base.ecrire_etat("exports_etat", etats)

        async def publier() -> None:
            try:
                await self.publier()
            except Exception:  # noqa: BLE001 : le cycle suivant publiera
                log.exception("publication après l'import MyElectricalData")

        if attendre:
            await publier()
        else:
            self._publication_med = asyncio.create_task(publier())

    async def controle_edf(self, quotidien: dict) -> dict:
        """Comparaison des jours recalculés avec ma-conso-quotidienne (arrondie au kWh)."""
        jours = {r["jour"]: r for r in await self.base.jours(min(quotidien), max(quotidien))} if quotidien else {}
        ecarts = [abs(jours[j]["total_kwh"] - v) for j, v in quotidien.items() if j in jours and jours[j]["total_kwh"] is not None]
        return {"jours": len(ecarts), "ecart_moyen": round(sum(ecarts) / len(ecarts), 3) if ecarts else None,
                "ecart_max": round(max(ecarts), 3) if ecarts else None}

    # ------------------------------------------------------------------ catalogue des offres et contrat

    async def actualiser_catalogue(self) -> str:
        """Télécharge catalogue.json du dépôt public ; garde le catalogue actuel en cas d'échec."""
        if not self.cfg.url_catalogue:
            return "désactivé"
        try:
            async with aiohttp.ClientSession() as s, s.get(self.cfg.url_catalogue, timeout=aiohttp.ClientTimeout(total=60)) as r:
                r.raise_for_status()
                cat = reunir(json.loads(await r.text()))
        except Exception as e:  # noqa: BLE001
            self.noter(f"Catalogue des offres non téléchargé ({e}) : version locale gardée", "warning")
            return "échec"
        if not catalogue_valide(cat):
            self.noter("Catalogue téléchargé invalide : version locale gardée", "warning")
            return "invalide"
        if cat.get("genere_le", "") <= self.catalogue.base.get("genere_le", ""):
            return "à jour"
        if self.cfg.cache_catalogue:
            Path(self.cfg.cache_catalogue).write_text(json.dumps(cat, ensure_ascii=False), encoding="utf-8")
        self.catalogue.remplacer_base(cat, "téléchargé")
        self.noter(f"Catalogue des offres mis à jour ({len(cat['fournisseurs'])} fournisseurs)")
        return "mis à jour"

    async def boucle_versions(self) -> None:
        """Versions publiées sur GitHub, toutes les 6 heures. Sans Internet, la couleur de la version reste neutre."""
        while True:
            try:
                self.versions_publiees = await versions.telecharger()
                attente = 6 * 3600
            except Exception as e:  # noqa: BLE001 : simple indication, jamais une erreur pour l'utilisateur
                log.debug("Versions publiées illisibles : %s", e)
                attente = 3600
            await asyncio.sleep(attente)

    async def lire_firmware(self) -> None:
        """Version du ZLinky dans Home Assistant (en source MQTT, elle vient du message) : la plus récente entre le registre
        des appareils, qui garde parfois l'ancienne après une mise à jour, et l'entité « update » du ZLinky."""
        if self.cfg.mode_demo or self.cfg.source == "mqtt" or not self.ha.connecte.is_set():
            return
        entites = {e["entity_id"]: e.get("device_id") for e in await self.ha.commande("config/entity_registry/list", delai=30)}
        ids = {entites.get(self.cfg.entite(g) or "") for g in ("sinsts", "east", "easf01", "prm")} - {None}
        for a in await self.ha.commande("config/device_registry/list", delai=30) if ids else []:
            if a["id"] in ids and (n := fw.du_registre(a)):
                maj = {e for e, appareil in entites.items() if appareil == a["id"] and e.startswith("update.")}
                etats = await self.ha.etats() if maj else []
                self.firmware = max(n, *(fw.numero((s.get("attributes") or {}).get("installed_version")) or 0
                                         for s in etats if s["entity_id"] in maj), 0)
                return

    async def boucle_firmware(self) -> None:
        """Version installée toutes les 10 minutes, versions publiées par LiXee toutes les 6 heures."""
        lues, essais = 0.0, 0
        while True:
            essais += 1
            try:
                await self.lire_firmware()
            except Exception as e:  # noqa: BLE001 : simple indication
                log.debug("Version du ZLinky illisible : %s", e)
            if not lues or time.monotonic() - lues > 6 * 3600:
                try:
                    self.firmwares_publies = await fw.telecharger()
                    lues = time.monotonic()
                except Exception as e:  # noqa: BLE001 : simple indication, jamais une erreur pour l'utilisateur
                    log.debug("Versions du ZLinky illisibles : %s", e)
            # Au démarrage, Home Assistant ou Internet peut manquer : quelques essais rapprochés
            await asyncio.sleep(600 if (self.firmware and lues) or essais > 5 else 60)

    async def boucle_catalogue(self) -> None:
        while True:
            await self.actualiser_catalogue()
            await asyncio.sleep(24 * 3600)

    # ------------------------------------------------------------------ couleurs Tempo publiées par RTE

    async def actualiser_rte(self) -> bool:
        """Couleurs du jour et du lendemain publiées par RTE ; une seule note dans le journal par série d'échecs."""
        try:
            couleurs = await rte.telecharger()
        except Exception as e:  # noqa: BLE001
            if not self._rte_en_echec:
                self.noter(f"Couleurs Tempo de RTE non disponibles ({e}) : couleur du compteur seulement", "warning")
            self._rte_en_echec = True
            return False
        if self._rte_en_echec:
            self.noter("Couleurs Tempo de RTE de nouveau disponibles")
        self._rte_en_echec = False
        self.rte_couleurs.update(couleurs)
        limite = aujourd_hui() - timedelta(days=7)
        self.rte_couleurs = {j: c for j, c in self.rte_couleurs.items() if j >= limite}
        return True

    async def boucle_rte(self) -> None:
        """Toutes les 15 min tant que la couleur de demain n'est pas publiée (de 10 h à minuit), sinon toutes les heures."""
        if not self.cfg.rte_tempo:
            return
        while True:
            await self.actualiser_rte()
            m = maintenant().astimezone(PARIS)
            connue = jour_tempo(m) + timedelta(days=1) in self.rte_couleurs
            await asyncio.sleep(900 if not connue and m.hour >= 10 else 3600)

    async def appliquer_contrat(self, fournisseur: str, offre: str, type_: str, puissance: int, remplacer: bool = True) -> dict:
        """Prix et abonnements datés de l'offre choisie (historique compris), puis recalcul des coûts."""
        attendu = {"TEMPO": "TEMPO", "HC": "HC_HP", "BASE": "BASE"}[self.option]
        if type_ != attendu:
            raise ValueError(f"Le compteur est en option {LIBELLES_OPTION[self.option]} : choisissez une offre "
                             f"{ {'TEMPO': 'Tempo', 'HC_HP': 'HC/HP', 'BASE': 'Base'}[attendu]} pour le calcul des coûts")
        historique = self.catalogue.historique_contrat(fournisseur, offre, type_, puissance)
        if not historique:
            raise ValueError(f"Pas de grille {offre} à {puissance} kVA chez {fournisseur}")
        prix, abonnements = [], []
        for g in historique:
            debut = date.fromisoformat(g["valid_from"]) if g.get("valid_from") else date(2000, 1, 1)
            for c in COULEURS:
                for t in TARIFS:
                    if type_ == "TEMPO":
                        p = g[f"tempo_{COULEUR_EN[c].lower()}_{t.lower()}"]
                    elif type_ == "HC_HP":  # hors Tempo, la grille est la même pour toutes les « couleurs »
                        p = g["hc_price"] if t == "HC" else g["hp_price"]
                    else:
                        p = g["base_price"]
                    prix.append(LignePrix(debut, c, t, p))
            abonnements.append((debut, g["subscription_price"]))
        await self.base.remplacer_contrat(prix, abonnements, remplacer)
        contrat = {"fournisseur": fournisseur, "offre": offre, "type": type_, "puissance": puissance,
                   "applique_le": maintenant().isoformat(), "grilles": len(historique)}
        await self.base.ecrire_etat("contrat", contrat)
        self.noter(f"Offre {fournisseur} {offre} {puissance} kVA appliquée ({len(historique)} grille(s) datée(s))")
        asyncio.create_task(self.recalculer_tout())
        return contrat

    async def appliquer_contribution_locale(self, data: dict) -> None:
        err, _ = valider(data)
        if err:
            raise ValueError("; ".join(err[:5]))
        locales = [c for c in self.catalogue.locales]
        locales.append(data)
        await self.base.ecrire_etat("contributions_locales", locales)
        self.catalogue.appliquer_locales(locales)
        self.noter(f"Contribution locale appliquée : {data['provider_name']} ({len(data.get('offers', []))} grille(s))")

    async def oublier_contributions_locales(self) -> None:
        await self.base.ecrire_etat("contributions_locales", [])
        self.catalogue.appliquer_locales([])

    # ------------------------------------------------------------------ comparatif des offres

    async def _plages_hc(self, reglages: dict) -> tuple[str, str | None]:
        """(plages d'heures creuses à appliquer, celles détectées sur le compteur)."""
        detectees = None
        try:
            detectees = await self.plages_hc_detectees()
        except Exception:  # noqa: BLE001
            log.debug("plages HC", exc_info=True)
        return reglages.get("plages_hc") or detectees or "22:00-06:00", detectees

    async def comparer_offres(self, debut: date | None = None, fin: date | None = None,
                              plages: str | None = None) -> dict[str, Any]:
        """Consommation réelle de la période chiffrée au prix actuel de chaque offre du catalogue."""
        reglages = await self.base.lire_etat("comparatif", {}) or {}
        if plages is not None:
            cmp.lire_plages(plages)  # refuse une saisie illisible avant de l'enregistrer
            reglages["plages_hc"] = plages
            await self.base.ecrire_etat("comparatif", reglages)
        texte_plages, detectees = await self._plages_hc(reglages)
        d0, d1 = cmp.periode_defaut(aujourd_hui())
        debut, fin = debut or max(d0, min(await self.arrivee() or d0, d1)), fin or d1
        lignes = await self.base.courbe(bornes_jour(debut)[0], bornes_jour(fin)[1])
        # Jours EJP réels du calendrier EDF s'ils couvrent la période, sinon les jours rouges Tempo
        ejp = sg.jours_ejp((self.signaux.get("ejp") or {}).get("donnees"))
        connus = (self.signaux.get("ejp") or {}).get("donnees", {}).get("connus_depuis") if ejp is not None else None
        if connus and date.fromisoformat(connus) > debut:
            ejp = None
        conso = cmp.ventiler(lignes, cmp.lire_plages(texte_plages), ejp)
        # Contrat actuel hors catalogue : grille Tempo et abonnement en vigueur aujourd'hui
        jour = aujourd_hui()
        prix_actuels: dict[tuple[str, str], float] = {}
        for l in sorted(await self.base.lignes_prix(), key=lambda l: l["debut"]):
            if l["debut"] <= jour:
                prix_actuels[(l["couleur"], l["tarif"])] = l["prix"]
        grille = None
        type_grille = {"TEMPO": "TEMPO", "HC": "HC_HP", "BASE": "BASE"}[self.option]
        if len(prix_actuels) == 6:
            grille = {f"tempo_{COULEUR_EN[c].lower()}_{t.lower()}": prix_actuels[(c, t)] for c, t in prix_actuels}
            # Hors Tempo, la grille est la même pour toutes les « couleurs » : colonne Bleu
            grille.update(base_price=prix_actuels[("BLEU", "HP")], hc_price=prix_actuels[("BLEU", "HC")],
                          hp_price=prix_actuels[("BLEU", "HP")])
            abos = [m for d, m in sorted(await self.base.abonnements()) if d <= jour]
            contrat = contrat_du(await self.base.contrats(), jour)
            grille["subscription_price"] = abos[-1] if abos else (contrat.abonnement if contrat else 0.0)
        res = cmp.comparer(conso, cmp.offres_en_vigueur(self.catalogue.cat, jour), int(self.puissance_kva or 6),
                           await self.base.lire_etat("contrat"), grille, type_grille)
        contrat_mens = contrat_du(await self.base.contrats(), jour)
        res["mensualite"] = contrat_mens.mensualite if contrat_mens and contrat_mens.mensualite else None
        res["plages_hc"] = texte_plages
        res["plages_hc_detectees"] = detectees
        return res

    # ------------------------------------------------------------------ consommation par appareil

    async def _appareils(self, debut: date, fin: date, un_seul: str | None = None, estimer: bool = True):
        """(appareils suivis, kWh par heure de chacun, contexte de calcul). Compteur immobile : kWh estimés d'après la puissance."""
        suivis = [a for a in await self.ha.appareils() if un_seul in (None, a["id"])]
        d0, d1 = bornes_jour(debut)[0], bornes_jour(fin)[1]
        heures = await self.ha.consommations([a["id"] for a in suivis], d0, d1) if suivis else {}
        muets = [a for a in suivis if estimer and a.get("puissance") and ap.compteur_immobile(heures.get(a["id"], []))]
        if muets:
            puissances = await self.ha.puissances(sorted({a["puissance"] for a in muets}), d0, d1)
            for a in muets:
                if estimees := ap.energie(puissances.get(a["puissance"], [])):
                    heures[a["id"]], a["estime"] = estimees, True
        demi: dict[datetime, list[float]] = {}
        for l in await self.base.courbe(d0, d1):
            if l["kwh"] is not None:
                demi.setdefault(l["debut"].replace(minute=0), []).append(float(l["kwh"]))
        maison = {h: sum(v) for h, v in demi.items() if len(v) == 2}
        # Avec des panneaux, un appareil peut dépasser ce que le Linky a compté : le soleil fournit le reste
        for h, kwh in (await self._production_lisible()).items():
            if maison.get(h):  # 0 : relevé du Linky manquant, laissé tel quel
                maison[h] += kwh
        reglages = await self.base.lire_etat("comparatif", {}) or {}
        plages, _ = await self._plages_hc(reglages)
        couleurs = await self.base.couleurs(debut - timedelta(days=1), fin)
        ctx = ap.Contexte(self.option, {j: c for j, (c, _) in couleurs.items()}, cmp.lire_plages(plages), await self.base.grille(),
                          int(self.puissance_kva or 6), maison)
        return suivis, heures, ctx, plages

    async def appareils(self, debut: date, fin: date, depuis: datetime | None = None, jusqua: datetime | None = None) -> dict[str, Any]:
        """Chaque appareil suivi par Home Assistant : kWh et coût par jour (bornes à l'heure : compteur)."""
        suivis, heures, ctx, plages = await self._appareils(debut, fin)
        if depuis or jusqua:
            heures = {i: [(h, k) for h, k in l if (not depuis or h >= depuis) and (not jusqua or h < jusqua)] for i, l in heures.items()}
        auj = aujourd_hui()

        def calculer() -> list[dict[str, Any]]:
            l = [{"id": a["id"], "nom": ap.nom_court(a["nom"]), "compris_dans": a.get("compris_dans"), "estime": a.get("estime", False),
                  "watts": a.get("watts"), "allume": a.get("allume"), "joignable": a.get("joignable"),
                  **ap.par_jour(ctx, heures.get(a["id"], []), debut, fin, auj)} for a in suivis]
            return sorted(l, key=lambda l: (-l["total_kwh"], l["nom"].casefold()))

        lignes = await asyncio.to_thread(calculer)  # un an et 30 appareils : le reste de l'add-on n'attend pas
        return {"debut": debut, "fin": fin, "offre": ctx.offre, "plages_hc": plages, "appareils": lignes}

    async def _periode_appareils(self, debut: datetime, fin: datetime) -> dict[str, Any]:
        return await self.appareils(jour_local(debut), max(jour_local(debut), jour_local(fin - timedelta(hours=1))), debut, fin)

    async def _clore_periode(self, quel: str, c: dict[str, Any], fin: datetime, auto: bool) -> dict[str, Any]:
        """Archive la période en cours et repart de `fin`. Home Assistant injoignable : l'erreur remonte, rien ne change."""
        debut = datetime.fromisoformat(c["depuis"])
        bilan = ap.resume(await self._periode_appareils(debut, fin), debut, fin, auto)
        c = {**c, "depuis": fin.isoformat(), "periodes": [bilan, *c.get("periodes", [])][:ap.PERIODES_MAX]}
        if c.get("prevue") and bornes_jour(date.fromisoformat(c["prevue"]))[0] <= fin:
            c["prevue"] = None
        await self.base.ecrire_etat(ap.COMPTEURS[quel], c)
        self.noter(f"Appareils : compteur {({'annee': 'de l’année', 'libre': 'libre'}).get(quel, 'du contrat')} remis à zéro au {fin.astimezone(PARIS):%d/%m/%Y %H:%M}, période précédente archivée")
        return c

    async def tenir_compteur_appareils(self, quel: str = "contrat") -> dict[str, Any]:
        """Réglages du compteur, après les remises à zéro automatiques arrivées à échéance."""
        async with self._verrou_compteur:
            c = await self.base.lire_etat(ap.COMPTEURS[quel]) or {}
            if quel == "annee" and not c:  # rien à régler : du 1er janvier au 31 décembre
                c = {"depuis": bornes_jour(aujourd_hui().replace(month=1, day=1))[0].isoformat(), "annuel": "1/1"}
                await self.base.ecrire_etat(ap.COMPTEURS[quel], c)
            while c.get("depuis"):
                prevue = date.fromisoformat(c["prevue"]) if c.get("prevue") else None
                limite = ap.prochaine_remise(datetime.fromisoformat(c["depuis"]), c.get("annuel"), prevue)
                # Un quart d'heure de marge : Home Assistant doit avoir écrit les statistiques de la dernière heure
                if not limite or maintenant() < limite + timedelta(minutes=15):
                    break
                c = await self._clore_periode(quel, c, limite, auto=True)
            return c

    async def compteur_appareils(self, quel: str = "contrat") -> dict[str, Any]:
        """Consommation des appareils depuis la dernière remise à zéro, et bilans des périodes précédentes."""
        c = await self.tenir_compteur_appareils(quel)
        if not c.get("depuis"):
            return {"compteur": None}
        debut = datetime.fromisoformat(c["depuis"])
        r = await self.appareils(jour_local(debut), aujourd_hui(), debut)
        # Bilan provisoire en base : une sauvegarde SQL contient ainsi la période en cours
        await self.base.ecrire_etat("appareils_en_cours" if quel == "contrat" else f"appareils_en_cours_{quel}", ap.resume(r, debut, maintenant(), False))
        prevue = date.fromisoformat(c["prevue"]) if c.get("prevue") else None
        return {**r, "compteur": {"depuis": debut, "annuel": c.get("annuel"), "prevue": c.get("prevue"),
                                  "prochaine": ap.prochaine_remise(debut, c.get("annuel"), prevue), "periodes": c.get("periodes", [])}}

    async def regler_compteur_appareils(self, d: dict[str, Any]) -> None:
        """Compteur du contrat : « regler » (départ et remise à zéro annuelle), « zero » (maintenant) ou « annuler » (la dernière remise à zéro).
        Compteur libre (quel : « libre ») : « zero » et « annuler » seulement ; annuler la première remise à zéro le supprime."""
        action, auj, quel = d.get("action"), aujourd_hui(), d.get("quel", "contrat")
        if quel not in ("contrat", "libre") or (quel == "libre" and action == "regler"):
            raise ValueError("Action inconnue pour ce compteur")
        if action in ("zero", "annuler"):
            await self.tenir_compteur_appareils(quel)
        async with self._verrou_compteur:
            c = await self.base.lire_etat(ap.COMPTEURS[quel]) or {}
            if action == "zero":
                heure = maintenant().replace(minute=0, second=0, microsecond=0)
                if not c.get("depuis"):
                    c = {**c, "depuis": heure.isoformat()}
                elif datetime.fromisoformat(c["depuis"]) >= heure:
                    raise ValueError("Le compteur vient déjà d'être remis à zéro : il repart à l'heure pile")
                else:
                    await self._clore_periode(quel, c, heure, auto=False)
                    return
            elif action == "annuler":
                if quel == "libre" and c.get("depuis") and not c.get("periodes"):
                    c = {}
                elif not c.get("periodes") or c["periodes"][0]["auto"]:
                    raise ValueError("Aucune remise à zéro à annuler")
                else:
                    c = {**c, "depuis": c["periodes"][0]["debut"], "periodes": c["periodes"][1:]}
            elif action == "regler":
                try:
                    depart = date.fromisoformat(str(d.get("depuis") or ""))
                except ValueError:
                    raise ValueError("Date de départ attendue") from None
                c = {**c, "annuel": ap.lire_annuel(d.get("annuel")), "prevue": None}
                if depart > auj:  # remise à zéro prévue ; d'ici là, le compteur continue
                    if (depart - auj).days > ap.JOURS_MAX:
                        raise ValueError("Choisissez une date dans l'année qui vient")
                    c |= {"prevue": depart.isoformat(), "depuis": c.get("depuis") or bornes_jour(auj)[0].isoformat()}
                elif (auj - depart).days > ap.RECUL_MAX:
                    raise ValueError("Choisissez une date de moins de trois ans")
                elif not c.get("depuis") or jour_local(datetime.fromisoformat(c["depuis"])) != depart:
                    c["depuis"] = bornes_jour(depart)[0].isoformat()
            else:
                raise ValueError("Action inconnue")
            await self.base.ecrire_etat(ap.COMPTEURS[quel], c)

    async def journee_appareil(self, id_: str, jour: date, estimer: bool = False) -> dict[str, Any]:
        """Une journée d'un appareil, heure par heure ; estimée seulement si la période affichée l'est aussi."""
        suivis, heures, ctx, _ = await self._appareils(jour, jour, id_, estimer)
        if not suivis:
            raise ValueError("Appareil absent du tableau de bord Énergie de Home Assistant")
        h = heures.get(id_, [])
        total = ap.par_jour(ctx, h, jour, jour, aujourd_hui())["jours"][0]
        return {"id": id_, "nom": ap.nom_court(suivis[0]["nom"]), "estime": suivis[0].get("estime", False), "offre": ctx.offre, "total": total, "heures": ap.par_heure(ctx, h)}

    # ------------------------------------------------------------------ signaux publics (Tempo, EJP, EcoWatt…)

    async def actualiser_signaux(self, force: bool = False) -> dict[str, dict[str, Any]]:
        """Chaque source à son rythme (sg.SOURCES) ; une erreur n'efface pas les dernières données lues."""
        jour = aujourd_hui()
        async with aiohttp.ClientSession() as session:
            taches = {
                "tempo": lambda: sg.tempo(session, jour),
                "ejp": lambda: sg.ejp(session, jour),
                "ecowatt": lambda: sg.ecowatt(session, self.cfg.rte_ecowatt_cle),
                "carbone": lambda: sg.carbone(session),
                "enedis": lambda: sg.enedis(session),
                "pp": lambda: sg.pp(session, jour),
            }
            if self.cfg.mode_demo:  # calendrier Tempo fictif de la démo, à la place de celui de RTE
                async def tempo_demo() -> dict[str, Any]:
                    d0, d1, _ = sg.saison_tempo(jour)
                    couleurs = {j: c for j, (c, _) in (await self.base.couleurs(d0, d1)).items()}
                    # Calendrier fictif : couleur du jour et du lendemain, pas encore en base
                    for j, c in (getattr(self.ha, "couleurs", None) or {}).items():
                        if d0 <= j <= jour + timedelta(days=1):
                            couleurs.setdefault(j, c)
                    if self.rte_couleurs.get(jour + timedelta(days=1)):
                        couleurs[jour + timedelta(days=1)] = self.rte_couleurs[jour + timedelta(days=1)]
                    return sg.bilan_tempo(couleurs, jour)
                taches["tempo"] = tempo_demo

                async def pp_demo() -> dict[str, Any]:  # jours PP fictifs : les rouges du calendrier de la démo
                    couleurs = getattr(self.ha, "couleurs", None) or {}
                    d0, _ = sg.periode_livraison(jour)
                    return sg.lire_pp({"signals": [{"date": j.isoformat(), "isPp": c == "ROUGE"} for j, c in couleurs.items()
                                                   if d0 <= j <= jour + timedelta(days=2 if couleurs.get(j) == "ROUGE" else 1)]}, None, jour)
                taches["pp"] = pp_demo
            for cle, tache in taches.items():
                e = self.signaux.setdefault(cle, {"donnees": None, "maj": None, "erreur": None, "essai": None})
                essai = e.get("essai")
                if not force and essai and maintenant() - datetime.fromisoformat(essai) < timedelta(minutes=sg.SOURCES[cle]):
                    continue
                e["essai"] = maintenant().isoformat()
                try:
                    e["donnees"] = await tache()
                    e["maj"], e["erreur"] = e["essai"], None
                except Exception as err:  # noqa: BLE001
                    e["erreur"] = f"{type(err).__name__} : {err}"
                    log.debug("signal %s", cle, exc_info=True)
        return self.signaux

    async def boucle_signaux(self) -> None:
        if not self.cfg.signaux:
            return
        while True:
            try:
                await self.actualiser_signaux()
            except Exception:  # noqa: BLE001
                log.exception("signaux")
            await asyncio.sleep(300)

    # ------------------------------------------------------------------ export MQTT

    async def config_mqtt(self) -> mq.ConfigMqtt:
        return mq.ConfigMqtt.depuis(await self.base.lire_etat("mqtt", {}))

    async def enregistrer_config_mqtt(self, donnees: dict) -> mq.ConfigMqtt:
        ancienne = await self.base.lire_etat("mqtt", {}) or {}
        if not donnees.get("mot_de_passe") and ancienne.get("mot_de_passe") and not donnees.get("effacer_mot_de_passe"):
            donnees["mot_de_passe"] = ancienne["mot_de_passe"]
        cfg = mq.ConfigMqtt.depuis(donnees)
        await self.base.ecrire_etat("mqtt", {**cfg.__dict__, "dernier": ancienne.get("dernier"), "erreur": ancienne.get("erreur"),
                                            "decouverte_topics": ancienne.get("decouverte_topics")})
        return cfg

    async def config_mqtt_effective(self) -> mq.ConfigMqtt:
        """Avec « broker de Home Assistant » : hôte, port et identifiants fournis par le Supervisor (Mosquitto)."""
        cfg = await self.config_mqtt()
        if self.cfg.autonome:  # hors Home Assistant OS : pas de Supervisor, broker saisi à la main
            cfg.broker_ha = False
        if cfg.broker_ha and self.cfg.ha_jeton:
            try:
                async with aiohttp.ClientSession() as s, s.get(
                        "http://supervisor/services/mqtt", headers={"Authorization": f"Bearer {self.cfg.ha_jeton}"},
                        timeout=aiohttp.ClientTimeout(total=10)) as r:
                    if r.status == 200:
                        d = (await r.json()).get("data") or {}
                        cfg.hote, cfg.port = d.get("host", cfg.hote), int(d.get("port", cfg.port))
                        cfg.utilisateur, cfg.mot_de_passe = d.get("username", ""), d.get("password", "")
                        cfg.tls = bool(d.get("ssl", False))
            except Exception:  # noqa: BLE001 (Supervisor injoignable : réglages saisis)
                log.debug("services/mqtt", exc_info=True)
        return cfg

    # ------------------------------------------------------------------ production injectée et rachat (EDF OA)

    async def production(self, age_max: timedelta = timedelta(minutes=4)) -> dict[str, Any]:
        """Production injectée par jour, mois et année de contrat, avec le revenu du contrat de rachat."""
        if self._production_cache:
            quand, garde = self._production_cache
            # Panneaux pas encore lus (démarrage, Home Assistant muet) : nouvel essai bien plus tôt
            if maintenant() - quand < (min(age_max, timedelta(seconds=10)) if garde["panneaux"] in ("attente", "erreur") else age_max):
                return garde
        contrat = prod.ContratRachat.depuis(await self.base.lire_etat("rachat"))
        maxima = await self.base.maxima_journaliers("eait")
        jours = prod.energie_depuis_maxima(maxima)
        solaire = await self.autoconsommation(jours)
        res: dict[str, Any] = {"disponible": bool(maxima or solaire), "contrat": contrat.en_dict(), "solaire": solaire,
                               "panneaux": self._panneaux_etat}
        if maxima:
            res.update(premier_jour=maxima[0][0], **prod.bilan(jours, contrat, aujourd_hui()))
        self._production_cache = (maintenant(), res)
        return res

    async def _production_solaire(self) -> tuple[list[str], dict[datetime, float]]:
        """(compteurs des panneaux, kWh produits par heure depuis deux ans). La suite des lectures ne relit que la veille."""
        ids = self.cfg.production or await self.ha.panneaux()
        if not ids:
            return [], {}
        anciens, complete, heures = self._panneaux
        instant = maintenant()
        debut = bornes_jour(ajouter_mois(aujourd_hui().replace(day=1), -23))[0]
        if anciens == ids and complete and instant - complete < timedelta(hours=12):
            debut = max(debut, instant.replace(minute=0, second=0, microsecond=0) - timedelta(days=1))
            heures = {h: v for h, v in heures.items() if h < debut}
        else:
            complete, heures = instant, {}
        lues = await self.ha.consommations(ids, debut, instant)
        recentes = await self.ha.heure_entamee(ids, instant)
        for i in ids:
            par_heure = {**dict(recentes.get(i, [])), **dict(lues.get(i, []))}
            reelles, ecartees = sol.production_reelle(par_heure)
            for h, kwh in reelles.items():
                heures[h] = heures.get(h, 0.0) + kwh
            for h, kwh in ecartees.items():
                if (i, h) not in self._sauts_signales:
                    self._sauts_signales.add((i, h))
                    self.noter(f"Production de {i} ignorée le {h.astimezone(PARIS):%d/%m/%Y à %H h} : {kwh:.0f} kWh en une fois, "
                               "le compteur a sauté", "warning")
        self._panneaux = (ids, complete, heures)
        return ids, heures

    async def _production_lisible(self) -> dict[datetime, float]:
        """Production par heure ; si Home Assistant ne répond pas, la dernière lue."""
        try:
            return (await self._production_solaire())[1]
        except (ErreurHA, TimeoutError, OSError) as e:
            log.debug("Production solaire illisible : %s", e)
            return self._panneaux[2]

    async def autoconsommation(self, export: dict[date, float]) -> dict[str, Any] | None:
        """Production des panneaux, export, part consommée sur place et économie ; None sans panneaux connus."""
        if not self.ha.connecte.is_set():
            ids, _, heures = self._panneaux  # Home Assistant redémarre : dernières valeurs lues
            self._panneaux_etat = "attente"
        else:
            try:
                ids, heures = await self._production_solaire()
                self._panneaux_muets = False
                self._panneaux_etat = "lus" if ids else "aucun"
            except (ErreurHA, TimeoutError, OSError) as e:
                if not self._panneaux_muets:
                    self.noter(f"Production solaire illisible dans Home Assistant : {e or type(e).__name__}", "warning")
                    self._panneaux_muets = True
                ids, _, heures = self._panneaux
                self._panneaux_etat = "erreur"
        if not ids:
            return None
        if not heures:
            return {"compteurs": ids, "vide": True}
        debut, auj = jour_local(min(heures)), aujourd_hui()
        export_heure: dict[datetime, float] = {}
        precedent = None
        for h, v in await self.base.maxima_horaires("eait") if export else []:
            if precedent is not None and v > precedent:
                export_heure[h] = v - precedent
            precedent = v if precedent is None else max(v, precedent)
        soutire = {l["jour"]: l["total_kwh"] for l in await self.base.jours(debut, auj)}
        if export:
            # L'index n'est enregistré que s'il change : un jour où le Linky a relevé la consommation sans que l'injection
            # bouge est un jour sans export, pas un jour inconnu
            premier = min(export)
            export = {**{j: 0.0 for j, kwh in soutire.items() if j >= premier and kwh is not None}, **export}
        couleurs = {j: c for j, (c, _) in (await self.base.couleurs(debut - timedelta(days=1), auj)).items()}
        plages: list = []
        if self.option == "HC":
            reglages = await self.base.lire_etat("comparatif", {}) or {}
            plages = cmp.lire_plages(reglages.get("plages_hc") or await self.plages_hc_detectees() or "22:00-06:00")
        prix = sol.prix_heure(self.option, await self.base.grille(), couleurs, plages)

        def calculer_bilan() -> dict[str, Any]:
            # Jours sans soleil compris : sinon un jour de neige manquerait au taux du mois
            production = list(heures.items())
            vus = {jour_local(h) for h in heures}
            j = debut
            while j <= auj:
                if j not in vus:
                    production.append((bornes_jour(j)[0], 0.0))
                j += timedelta(days=1)
            return sol.bilan(sol.par_jour(production, export, export_heure, soutire, prix), auj)

        return {"compteurs": ids, "vide": False, "export_connu": bool(export), "premier_jour": debut,
                **await asyncio.to_thread(calculer_bilan)}

    async def enregistrer_contrat_rachat(self, donnees: dict) -> dict:
        contrat = prod.valider_contrat(donnees)
        await self.base.ecrire_etat("rachat", contrat.en_dict())
        self._production_cache = None
        self.noter(f"Contrat de rachat enregistré ({len(contrat.tarifs)} tarif(s))")
        return contrat.en_dict()

    # ------------------------------------------------------------------ étiquette énergie estimée du logement

    async def logement(self) -> dict[str, Any]:
        auj = aujourd_hui()
        return lg.bilan(await self.base.lire_etat("logement"), await self.base.jours(date(auj.year - 10, 1, 1), auj), auj)

    async def enregistrer_logement(self, donnees: dict) -> dict[str, Any]:
        await self.base.ecrire_etat("logement", lg.valider(donnees))
        self.noter("Description du logement enregistrée")
        return await self.logement()

    async def contenu_mqtt(self) -> dict[str, Any]:
        """Toutes les informations publiées, par sous-topic."""
        auj = aujourd_hui()
        lundi = auj - timedelta(days=auj.weekday())
        premier_mois, premier_an = auj.replace(day=1), auj.replace(month=1, day=1)
        lignes = await self.base.jours(min(premier_an, auj - timedelta(days=7)), auj)
        par_jour = {r["jour"]: r for r in lignes}
        entre = lambda a, b: [r for r in lignes if a <= r["jour"] <= b]  # noqa: E731
        inst = self.resume_instantane()
        c: dict[str, Any] = {
            "etat": {"en_ligne": True, "version": inst.get("version"), "publie_le": maintenant().isoformat(),
                     "mode_demo": self.cfg.mode_demo},
            "instantane": {k: inst.get(k) for k in ("puissance_souscrite_kva", "sinsts_va", "ltarf", "tarif_en_cours", "ngtf",
                                                    "couleur_jour", "couleur_demain", "couleur_demain_source", "smaxsn_va",
                                                    "ccasn_w", "index", "east", "tic_en_ligne", "tic_derniere",
                                                    "taux_charge", "eait", "rouge_annonce", "puissance_figee")},
            "consommation/aujourdhui": message_jour_ou_vide(par_jour.get(auj)),
            "consommation/hier": message_jour_ou_vide(par_jour.get(auj - timedelta(days=1))),
            "consommation/semaine": {"debut": lundi, **mq.resume_jours(entre(lundi, auj))},
            "consommation/mois": {"debut": premier_mois, **mq.resume_jours(entre(premier_mois, auj))},
            "consommation/annee": {"debut": premier_an, **mq.resume_jours(entre(premier_an, auj))},
            "consommation/7_jours": [mq.message_jour(r) for r in entre(auj - timedelta(days=7), auj - timedelta(days=1))],
        }
        try:
            c["mensuel"] = bilan_mois(par_jour, await self.base.contrats(), premier_mois, auj,
                                      await self.base.abonnements(), arrivee=await self.arrivee())
        except Exception:  # noqa: BLE001
            log.debug("mqtt mensuel", exc_info=True)
        try:
            grille = await self.base.grille()
            tarif = (c["instantane"] or {}).get("tarif_en_cours") or {}
            c["instantane"]["prix_kwh"] = grille.prix(auj, tarif.get("couleur"), tarif.get("tarif") or "")
            # Grille en vigueur (offre choisie dans Contrat, tenue à jour par le catalogue) et abonnement du mois
            if not grille.vide():
                contrat = contrat_du(await self.base.contrats(), auj)
                abonnement = abonnement_du(await self.base.abonnements(), auj)
                c["prix"] = {**grille.actuelle(auj),
                             "abonnement": abonnement if abonnement is not None else (contrat.abonnement if contrat else None),
                             "offre": await self.base.lire_etat("contrat")}
        except Exception:  # noqa: BLE001
            log.debug("mqtt prix", exc_info=True)
        try:
            c["periode"] = await self.bilan_periode_facturation()
        except Exception:  # noqa: BLE001
            log.debug("mqtt période", exc_info=True)
        try:
            c["puissance"] = await self.analyser_puissance()
        except Exception:  # noqa: BLE001
            log.debug("mqtt puissance", exc_info=True)
        for cle, e in self.signaux.items():
            d = e.get("donnees")
            if d is None:
                continue
            if cle == "tempo":
                d = {k: v for k, v in d.items() if k != "calendrier"}
            if cle == "carbone":
                d = {k: v for k, v in d.items() if k != "points"}
            c[f"reseau/{cle}"] = {**d, "maj": e.get("maj")}
        try:
            p = await self.production()
            if p.get("resume"):  # index d'injection relevé
                r = p["resume"]
                c["production"] = {"aujourdhui": r["aujourdhui"]["kwh"], "hier": r["hier"]["kwh"], "mois": r["mois"]["kwh"],
                                   "annee": r["annee"]["kwh"], "annee_debut": r["annee"]["debut"],
                                   "revenu_mois": r["mois"]["euros"], "revenu_annee": r["annee"]["euros"],
                                   "revenu_hier": r["hier"]["euros"], "prix_rachat": r["prix_actuel"]}
        except Exception:  # noqa: BLE001
            log.debug("mqtt production", exc_info=True)
        # Comparatif : recalculé au plus toutes les 6 heures
        if not self._comparatif_cache or maintenant() - self._comparatif_cache[0] > timedelta(hours=6):
            try:
                self._comparatif_cache = (maintenant(), await self.comparer_offres())
            except Exception:  # noqa: BLE001
                log.debug("mqtt comparatif", exc_info=True)
        if self._comparatif_cache:
            r = self._comparatif_cache[1]
            garder = ("rang", "fournisseur", "offre", "type", "total", "par_mois", "ecart", "ecart_mois")
            c["comparatif"] = {"periode": r["periode"], "rang_actuel": r["rang_actuel"], "nombre": len(r["offres"]),
                               "actuel": {k: (r["actuel"] or {}).get(k) for k in garder} if r["actuel"] else None,
                               "moins_cheres": [{k: o.get(k) for k in garder} for o in r["offres"][:5]]}
        return c

    async def contenu_partage(self, age_max: timedelta = timedelta(minutes=4)) -> dict[str, Any]:
        """Contenu enrichi de l'export, calculé une fois pour l'export MQTT et les notifications (même cycle de
        5 minutes) : bilan de période, analyse de puissance et comparatif ne sont pas recalculés deux fois."""
        if self._contenu_cache and maintenant() - self._contenu_cache[0] < age_max:
            return self._contenu_cache[1]
        contenu = mq.enrichir(await self.contenu_mqtt(), aujourd_hui())
        self._contenu_cache = (maintenant(), contenu)
        return contenu

    async def publier_mqtt(self, forcer_decouverte: bool = False) -> dict:
        cfg = await self.config_mqtt_effective()
        messages = mq.topics(self.prm or "", cfg.prefixe, await self.contenu_partage(age_max=timedelta(seconds=30)
                                                                                    if forcer_decouverte else timedelta(minutes=4)))
        messages.sort(key=lambda m: m[0].endswith("/etat"))  # « etat » en dernier (QoS 1, accusé de réception attendu)
        etat = await self.base.lire_etat("mqtt", {}) or {}
        # Découverte : configurations conservées ; celles publiées avant et plus d'actualité sont effacées (charge vide)
        inst = self.resume_instantane()
        config = mq.decouverte(self.prm or "", cfg, inst.get("version"), ngtf=inst.get("ngtf"),
                               avec_injection=inst.get("eait") is not None, option=self.option_connue) if cfg.decouverte else []
        nouveaux = [t for t, _ in config]
        # Republiée seulement si elle change (ou change de broker), et au moins une fois par heure par sécurité :
        # moins de trafic, notamment à travers un pont Mosquitto
        empreinte = mq.empreinte(config, f"{cfg.hote}:{cfg.port}")
        precedente = etat.get("decouverte_le")
        a_jour = (not forcer_decouverte and etat.get("decouverte_empreinte") == empreinte and precedente
                  and maintenant() - datetime.fromisoformat(precedente) < DECOUVERTE_RAPPEL)
        conserves = [] if a_jour else config + [(t, "") for t in etat.get("decouverte_topics") or [] if t not in nouveaux]
        await self._chercher_doublon(cfg)
        self._mqtt_envoyes += [d for t, ch in messages if t.endswith("/etat") and (d := json.loads(ch).get("publie_le"))]
        n = await mq.publier(cfg, messages, conserves)
        dernier = {"le": maintenant().isoformat(), "messages": n, "broker": f"{cfg.hote}:{cfg.port}",
                   "entites": len(config), "decouverte_publiee": not a_jour}
        nouvel_etat = {**etat, "dernier": dernier, "erreur": None, "decouverte_topics": nouveaux}
        if not a_jour:
            nouvel_etat |= {"decouverte_empreinte": empreinte, "decouverte_le": maintenant().isoformat()}
        await self.base.ecrire_etat("mqtt", nouvel_etat)
        return dernier

    async def _chercher_doublon(self, cfg: mq.ConfigMqtt) -> None:
        """Un autre Linky TIC publie-t-il ce compteur ? Le message « etat » conservé par le broker change alors sans que cet
        add-on l'ait écrit. La première lecture sert de repère : elle peut dater d'une version arrêtée depuis."""
        try:
            lu = await mq.dernier_etat(cfg, self.prm or "")
        except Exception:  # noqa: BLE001 (lecture refusée par le broker : la publication n'en dépend pas)
            log.debug("mqtt doublon", exc_info=True)
            return
        date_lue, cible = (lu or {}).get("publie_le"), (cfg.hote, cfg.port, cfg.prefixe, self.prm)
        if cible != self._mqtt_cible:  # broker, préfixe ou compteur changé : nouveau repère
            self._mqtt_cible, self._mqtt_doublon, self._mqtt_vu = cible, None, date_lue
            return
        if date_lue and date_lue not in self._mqtt_envoyes and date_lue != self._mqtt_vu:
            if not self._mqtt_doublon:
                self.noter(f"Un autre Linky TIC (version {lu.get('version') or '?'}) publie aussi ce compteur par MQTT : "
                           "arrêtez l'un des deux", "warning")
            self._mqtt_doublon = {"version": lu.get("version"), "vu": maintenant()}
        elif self._mqtt_doublon and maintenant() - self._mqtt_doublon["vu"] > DOUBLON_OUBLI:
            self._mqtt_doublon = None
            self.noter("Export MQTT : plus aucun autre Linky TIC ne publie ce compteur")
        self._mqtt_vu = date_lue or self._mqtt_vu

    @property
    def mqtt_doublon(self) -> str | None:
        """Version de l'autre add-on, « ? » si elle est inconnue ; None s'il n'y en a pas."""
        return (self._mqtt_doublon["version"] or "?") if self._mqtt_doublon else None

    # ------------------------------------------------------------------ capteurs Home Assistant (MQTT, direct ou YAML)

    def entites_ha(self) -> list[tuple]:
        inst = self.resume_instantane()
        return mq.entites(inst.get("ngtf"), inst.get("eait") is not None, self.option_connue)

    async def config_capteurs(self) -> dict[str, Any]:
        """Mode des capteurs. La découverte MQTT active l'emporte : les entités ne sont jamais créées deux fois."""
        e = await self.base.lire_etat("capteurs", {}) or {}
        m = await self.config_mqtt()
        mode = e.get("mode") if e.get("mode") in cap.MODES else "aucun"
        mode = "mqtt" if m.actif and m.decouverte else "aucun" if mode == "mqtt" else mode
        return {"mode": mode, "prefixe": e.get("prefixe") or cap.PREFIXE_DEFAUT, "entites": e.get("entites") or [],
                "ignores": e.get("ignores") or [], "dernier": e.get("dernier"), "erreur": e.get("erreur")}

    async def enregistrer_capteurs(self, d: dict) -> str:
        """Change de mode : les capteurs de l'ancien mode sont retirés avant de créer ceux du nouveau."""
        mode = str(d.get("mode") or "")
        if mode not in cap.MODES:
            raise ValueError("Mode de capteurs inconnu")
        prefixe = cap.valider_prefixe(d.get("prefixe"))
        if mode == "rest" and not self.ha.connecte.is_set():
            raise ValueError("Home Assistant n'est pas connecté : ce mode écrit directement dans Home Assistant")
        if mode == "rest" and not await self._ha_demarre():
            raise ValueError("Home Assistant finit de démarrer : réessayez dans une minute")
        avant = await self.config_capteurs()
        if avant["entites"] and (mode != "rest" or prefixe != avant["prefixe"]):
            await self._retirer_capteurs(avant["entites"])
            avant["entites"] = []
        brut = await self.base.lire_etat("mqtt", {}) or {}
        if avant["mode"] == "mqtt" and mode != "mqtt":
            await self.base.ecrire_etat("mqtt", {**brut, "decouverte": False})
            try:
                await self.publier_mqtt(forcer_decouverte=True)  # efface les configurations conservées sur le broker
            except Exception as err:
                await self.base.ecrire_etat("mqtt", brut)
                raise ValueError(f"Broker MQTT injoignable, les capteurs MQTT ne peuvent pas être retirés : {err}") from None
            if mode == "rest":
                await asyncio.sleep(DELAI_RETRAIT_MQTT)  # Home Assistant retire les entités MQTT, dont les noms sont repris
        await self.base.ecrire_etat("capteurs", {"mode": mode, "prefixe": prefixe, "entites": avant["entites"]})
        if mode == "mqtt":
            await self.base.ecrire_etat("mqtt", {**brut, "actif": True, "decouverte": True})
            try:
                r = await self.publier_mqtt(forcer_decouverte=True)
            except Exception as err:
                await self.base.ecrire_etat("mqtt", brut)
                raise ValueError(f"Broker MQTT injoignable : {err}. Vérifiez la carte MQTT ci-dessous") from None
            return f"{r['entites']} entités publiées par MQTT"
        if mode == "rest":
            r = await self.publier_capteurs(controler=True)
            return f"{r['entites']} capteurs écrits dans Home Assistant"
        return "Copiez la configuration ci-dessous dans Home Assistant" if mode == "yaml" else "Seuls les capteurs de la carte Linky sont publiés"

    async def _ha_demarre(self) -> bool:
        """Home Assistant a fini de démarrer : avant, les entités des autres intégrations ne sont pas toutes chargées, et
        écrire un capteur du même nom leur prendrait leur place."""
        commande = getattr(self.ha, "commande", None)
        return commande is None or (await commande("get_config", delai=20) or {}).get("state", "RUNNING") == "RUNNING"

    async def _retirer_capteurs(self, entites: list[str]) -> None:
        for e in entites:
            await self.ha.supprimer_etat(e)

    async def publier_capteurs(self, controler: bool = False) -> dict[str, Any]:
        """Mode « rest » : états écrits par l'API de Home Assistant."""
        c = await self.config_capteurs()
        etats = cap.etats(self.entites_ha(), await self.contenu_partage(), c["prefixe"])
        # Une entité du même nom, fournie par une autre intégration (MQTT, YAML…), n'est jamais écrasée
        if controler or not self._capteurs_controle or maintenant() - self._capteurs_controle > timedelta(hours=1):
            self._capteurs_dautrui = {s["entity_id"] for s in await self.ha.etats()
                                      if s["entity_id"] in etats and (s.get("attributes") or {}).get("origine") != cap.ORIGINE}
            self._capteurs_controle = maintenant()
        a_ecrire = {e: v for e, v in etats.items() if e not in self._capteurs_dautrui}
        for entite, (etat, attributs) in a_ecrire.items():
            await self.ha.ecrire_etat(entite, etat, attributs)
        await self._retirer_capteurs([e for e in c["entites"] if e not in etats])  # plus d'actualité (option du compteur changée)
        res = {"entites": len(a_ecrire), "ignores": sorted(self._capteurs_dautrui)}
        await self.base.ecrire_etat("capteurs", {"mode": c["mode"], "prefixe": c["prefixe"], "entites": list(a_ecrire), "ignores": res["ignores"],
                                                "dernier": maintenant().isoformat(), "erreur": None})
        return res

    async def valeurs_capteurs(self) -> dict[str, Any]:
        return cap.valeurs(self.entites_ha(), await self.contenu_partage(age_max=timedelta(seconds=55)))

    async def boucle_capteurs(self) -> None:
        """Toutes les 5 minutes, et dès le retour de Home Assistant : ces états ne survivent pas à son redémarrage."""
        prochaine, retour = maintenant(), True
        while True:
            retour = retour or not self.ha.connecte.is_set()  # gardé jusqu'à la publication qui suit la reconnexion
            if self.ha.connecte.is_set() and not self.import_en_cours and (retour or maintenant() >= prochaine):
                try:
                    c = await self.config_capteurs()
                    if c["mode"] == "rest" and not await self._ha_demarre():
                        await asyncio.sleep(5)
                        continue
                    if c["mode"] == "rest":
                        await self.publier_capteurs(controler=retour)
                    elif c["entites"]:  # découverte MQTT activée entre-temps
                        await self._retirer_capteurs(c["entites"])
                        await self.base.ecrire_etat("capteurs", {"mode": c["mode"], "prefixe": c["prefixe"], "entites": []})
                    retour = False
                except Exception as e:  # noqa: BLE001
                    ancien = await self.base.lire_etat("capteurs", {}) or {}
                    if ancien.get("erreur") != str(e):
                        self.noter(f"Capteurs Home Assistant en échec : {e}", "warning")
                    await self.base.ecrire_etat("capteurs", {**ancien, "erreur": str(e)})
                prochaine = maintenant() + timedelta(minutes=5)
            await asyncio.sleep(15)

    # ------------------------------------------------------------------ période de facturation, puissance

    async def reglages(self) -> dict[str, Any]:
        return await self.base.lire_etat("reglages", {}) or {}

    async def enregistrer_reglages(self, d: dict) -> dict[str, Any]:
        r = await self.reglages()
        # Seuls les réglages envoyés changent
        if "debut_periode" in d or not ({"arrivee", "compteur"} & set(d)):
            debut = str(d.get("debut_periode") or "1/1").strip()
            try:
                j, m = (int(x) for x in debut.split("/"))
                date(2000, m, j)
            except ValueError:
                raise ValueError("Début de période attendu sous la forme jour/mois, par exemple 13/10") from None
            r["debut_periode"] = f"{j}/{m}"
        if "arrivee" in d:
            try:
                a = date.fromisoformat(str(d["arrivee"])) if d["arrivee"] else None
            except ValueError:
                raise ValueError("Date d'arrivée illisible") from None
            if a and not date(2000, 1, 1) <= a <= aujourd_hui():
                raise ValueError("La date d'arrivée doit être passée")
            r["arrivee"] = a.isoformat() if a else None
        if "compteur" in d:
            if d["compteur"] not in ("auto", "mono", "tri"):
                raise ValueError("Compteur attendu : auto, mono ou tri")
            r["compteur"] = d["compteur"]
        await self.base.ecrire_etat("reglages", r)
        if "compteur" in d:
            await self._maj_puissance()
        return r

    async def arrivee(self) -> date | None:
        """Date d'arrivée dans le logement (réglage facultatif) : rien n'est compté ni estimé avant elle."""
        a = (await self.reglages()).get("arrivee")
        return date.fromisoformat(a) if a else None

    async def triphase(self) -> bool:
        """Compteur triphasé : réglage, sinon détecté d'après les valeurs de la phase 2."""
        choix = (await self.reglages()).get("compteur") or "auto"
        return self.triphase_detecte if choix == "auto" else choix == "tri"

    async def debut_periode(self) -> date:
        """Début de la période de facturation en cours (réglage « jour/mois », 1/1 par défaut)."""
        j, m = (int(x) for x in str((await self.reglages()).get("debut_periode") or "1/1").split("/"))
        auj = aujourd_hui()
        for annee in (auj.year, auj.year - 1):
            try:
                d = date(annee, m, j)
            except ValueError:
                d = date(annee, m, 28)
            if d <= auj:
                return d
        return date(auj.year, 1, 1)

    async def bilan_periode_facturation(self) -> dict[str, Any]:
        """Solde des mensualités depuis le début de la période et régularisation estimée en fin de période."""
        debut = await self.debut_periode()
        premier = date(debut.year, debut.month, 1)
        # L'année précédente aussi : les mois à venir sont estimés au coût du même mois un an avant
        lignes = await self.base.jours(ajouter_mois(premier, -12), ajouter_mois(premier, 13))
        b = bilan_periode({r["jour"]: r for r in lignes}, await self.base.contrats(), debut, aujourd_hui(),
                          await self.base.abonnements(), await self.arrivee())
        return {"debut": debut, "fin": b["fin"], "paye": b["paye"], "cout": b["cout"],
                "solde": b["solde"], "regularisation_estimee": b["projection_fin"]}

    def _abonnements_par_kva(self, contrat: dict | None) -> dict[int, float]:
        """Abonnement mensuel de l'offre actuelle à chaque puissance, d'après le catalogue."""
        if not contrat:
            return {}
        for fournisseur, o in cmp.offres_en_vigueur(self.catalogue.cat, aujourd_hui()):
            if (fournisseur, o.get("offer_name"), o.get("offer_type")) == (contrat.get("fournisseur"), contrat.get("offre"), contrat.get("type")):
                return {int(v["power_kva"]): float(v["subscription_price"]) for v in o.get("power_variants") or []
                        if v.get("power_kva") and v.get("subscription_price") is not None}
        return {}

    async def analyser_puissance(self) -> dict[str, Any] | None:
        if await self.triphase():
            return None  # le ZLinky donne le maximum de chaque phase, pas celui du total : aucun conseil possible
        auj = aujourd_hui()
        lignes = await self.base.jours(auj - timedelta(days=365), auj)
        return pu.analyser(lignes, self.puissance_kva, self._abonnements_par_kva(await self.base.lire_etat("contrat")))

    async def plages_hc_detectees(self) -> str | None:
        """Heures creuses du distributeur d'après l'index distributeur du STGE (30 derniers jours)."""
        fin = maintenant()
        _, lignes = await self.base.releves_periode("stge", fin - timedelta(days=30), fin, limite=20000)
        changements = []
        for r in lignes:
            s = decoder_stge(r["valeur"])
            if s:
                changements.append((r["instant"], s.index_distributeur))
        return cmp.plages_distributeur(changements, PARIS)

    # ------------------------------------------------------------------ notifications Home Assistant

    async def config_notifications(self) -> nt.ConfigNotif:
        return nt.ConfigNotif.depuis(await self.base.lire_etat("notifications", {}))

    async def enregistrer_notifications(self, d: dict) -> nt.ConfigNotif:
        ancien = await self.base.lire_etat("notifications", {}) or {}
        cfg = nt.ConfigNotif.depuis(d)
        await self.base.ecrire_etat("notifications", {**ancien, **cfg.__dict__})
        return cfg

    async def _envoyer(self, cfg: nt.ConfigNotif, alerte: nt.Alerte) -> None:
        domaine, service, donnees = nt.appel(cfg, alerte)
        commande = getattr(self.ha, "commande", None)
        if commande is None:  # mode démo
            self.noter(f"Notification (démo) : {alerte.titre}")
            return
        await commande("call_service", domain=domaine, service=service, service_data=donnees)

    async def tester_notification(self) -> str:
        cfg = await self.config_notifications()
        await self._envoyer(cfg, nt.Alerte("test", "Linky TIC : notification de test",
                                           f"Les alertes de Linky TIC arriveront ici ({cfg.service})."))
        return f"Notification envoyée par {cfg.service}"

    async def verifier_notifications(self) -> list[str]:
        cfg = await self.config_notifications()
        if not cfg.actif or not self.ha.connecte.is_set():
            return []
        etat = await self.base.lire_etat("notifications", {}) or {}
        envoyees: list[str] = etat.get("envoyees") or []
        contenu = await self.contenu_partage()
        nouvelles = [a for a in nt.evaluer(cfg, contenu, aujourd_hui(), maintenant(), self._demarrage) if a.cle not in envoyees]
        for a in nouvelles:
            await self._envoyer(cfg, a)
            envoyees.append(a.cle)
            self.noter(f"Notification : {a.titre}")
        if nouvelles:
            await self.base.ecrire_etat("notifications", {**etat, "envoyees": envoyees[-200:]})
        return [a.titre for a in nouvelles]

    async def boucle_notifications(self) -> None:
        while True:
            try:
                await self.verifier_notifications()
            except Exception as e:  # noqa: BLE001
                log.warning("notifications : %s", e)
            await asyncio.sleep(300)

    async def boucle_mqtt(self) -> None:
        try:  # Home Assistant ou ZLinky absent : la publication reprend quand même, avec ce qui est en base
            await asyncio.wait_for(self._pret.wait(), ATTENTE_PRET)
        except TimeoutError:
            await self._reprendre_prm()
        while True:
            attente = 300
            try:
                etat = await self.base.lire_etat("mqtt", {}) or {}
                cfg = mq.ConfigMqtt.depuis(etat)
                attente = cfg.intervalle * 60
                if cfg.actif:
                    await self.publier_mqtt()
            except Exception as e:  # noqa: BLE001
                etat = await self.base.lire_etat("mqtt", {}) or {}
                if etat.get("erreur") != str(e):
                    self.noter(f"Export MQTT en échec : {e}", "warning")
                await self.base.ecrire_etat("mqtt", {**etat, "erreur": str(e)})
            await self._pause(self._reveil_mqtt, max(60, attente))

    # ------------------------------------------------------------------ corrections de la base

    async def corriger_couleur(self, jour: date, couleur: str | None) -> None:
        """Couleur Tempo imposée pour un jour (prioritaire sur le compteur) ; None : retour à la couleur relevée."""
        if couleur:
            await self.base.noter_couleur(jour, couleur, "manuel")
            self.noter(f"Correction : couleur du {jour:%d/%m/%Y} fixée à {couleur}")
        else:
            await self.base.oublier_couleur_manuelle(jour)
            self.noter(f"Correction : couleur manuelle du {jour:%d/%m/%Y} retirée")
        await self._recalculer_corrige(jour, jour + timedelta(days=1))

    async def corriger_total(self, jour: date, kwh: float | None) -> None:
        """Total d'un jour passé saisi à la main (journée incomplète, panne…) ; None : retour à la valeur mesurée."""
        if kwh is None:
            if not await self.base.oublier_total(jour):
                raise ValueError("Ce jour n'a pas de total corrigé")
            await self.recalculer(jour, jour)
            await self._remplir_journaliers()
            self.noter(f"Correction : total du {jour:%d/%m/%Y} retiré, retour à la valeur mesurée")
        else:
            if jour >= aujourd_hui():
                raise ValueError("Choisissez un jour passé")
            if not 0 < kwh <= 2000:
                raise ValueError("Total attendu entre 0 et 2000 kWh")
            await self.base.fixer_totaux(await self._lignes_totaux({jour: round(kwh, 3)}))
            self.noter(f"Correction : total du {jour:%d/%m/%Y} fixé à {kwh:g} kWh")
        await self._apres_journaliers(True)

    async def supprimer_releves(self, grandeur: str, debut: datetime, fin: datetime) -> int:
        n = await self.base.supprimer_releves(grandeur, debut, fin)
        self._production_cache = None
        self.noter(f"Correction : {n} relevé(s) {grandeur} supprimé(s) du {debut.astimezone(PARIS):%d/%m/%Y %H:%M} "
                   f"au {fin.astimezone(PARIS):%d/%m/%Y %H:%M}")
        await self._recalculer_corrige(debut.astimezone(PARIS).date(), fin.astimezone(PARIS).date())
        return n

    async def _recalculer_corrige(self, premier: date, dernier: date) -> None:
        await self.recalculer(premier - timedelta(days=1), min(dernier + timedelta(days=1), aujourd_hui()))
        # Les cumuls ont changé : statistiques Énergie renvoyées depuis l'origine
        await self.base.ecrire_etat("statistiques_jusqua", "")
        await self.publier()

    # ------------------------------------------------------------------ export, restauration, envoi externe

    async def exporter_base(self) -> bytes:
        return await sv.exporter(self.cfg.dsn)

    async def restaurer_base(self, contenu: bytes) -> None:
        sv.verifier_fichier(contenu)
        dossier = Path(self.cfg.dossier_sauvegardes)
        try:
            dossier.mkdir(parents=True, exist_ok=True)
            (dossier / "avant_restauration.sql.gz").write_bytes(await self.exporter_base())
        except OSError as e:
            self.noter(f"Copie de la base avant restauration impossible ({e})", "warning")
        async with self._verrou_calcul:
            await sv.restaurer(self.cfg.dsn, contenu)
        await self.base.migrer()  # nouvelles migrations éventuelles, droits Grafana
        self.catalogue.appliquer_locales(await self.base.lire_etat("contributions_locales", []) or [])
        self.noter("Base restaurée depuis un export ; l'ancienne est gardée dans /data/sauvegardes/avant_restauration.sql.gz")
        await self.base.ecrire_etat("statistiques_jusqua", "")
        await self.publier()

    @property
    def racines_dossier(self) -> tuple[str, ...]:
        return sv.RACINES_CONTENEUR if self.cfg.autonome else sv.RACINES_ADDON

    async def destinations(self) -> list[dict]:
        """Destinations des sauvegardes. Avant la 0.9.11, il n'y avait qu'un envoi WebDAV : il est repris tel quel."""
        liste = await self.base.lire_etat("sauvegarde_destinations")
        if liste is None:
            ancienne = await self.base.lire_etat("sauvegarde_externe", {}) or {}
            liste = [{**ancienne, "id": "webdav", "nom": "WebDAV", "type": "webdav"}] if ancienne.get("url") else []
        return liste

    async def _destination(self, ident: str) -> dict:
        d = next((d for d in await self.destinations() if d["id"] == ident), None)
        if d is None:
            raise ValueError("Destination inconnue : rechargez la page")
        return d

    async def _noter_destination(self, ident: str, **champs: Any) -> None:
        async with self._verrou_destinations:  # plusieurs envois se terminent en même temps
            liste = await self.destinations()
            await self.base.ecrire_etat("sauvegarde_destinations", [{**d, **champs} if d["id"] == ident else d for d in liste])

    async def enregistrer_destination(self, donnees: dict) -> dict:
        async with self._verrou_destinations:
            liste = await self.destinations()
            ident = str(donnees.get("id") or "")
            ancienne = next((d for d in liste if d["id"] == ident), None)
            if ident and ancienne is None:
                raise ValueError("Destination inconnue : rechargez la page")
            if ancienne is None and len(liste) >= sv.MAX_DESTINATIONS:
                raise ValueError(f"{sv.MAX_DESTINATIONS} destinations au plus")
            if ancienne:
                donnees["type"] = ancienne["type"]
                if not donnees.get("mot_de_passe"):
                    donnees["mot_de_passe"] = ancienne.get("mot_de_passe")
            cfg = sv.config_destination(donnees)
            sv.valider_destination(cfg, self.racines_dossier)
            # Même dossier deux fois : chaque rotation supprimerait les copies de l'autre
            if any(d["id"] != ident and d["type"] == donnees["type"] and sv.adresse(sv.config_destination(d)) == sv.adresse(cfg) for d in liste):
                raise ValueError("Cette adresse est déjà utilisée par une autre destination")
            nom = " ".join(str(donnees.get("nom") or "").split())[:60] or sv.adresse(cfg)
            d = {"dernier": (ancienne or {}).get("dernier"), "erreur": None, **cfg.__dict__,
                 "id": ident or secrets.token_hex(4), "nom": nom, "type": donnees["type"]}
            liste = [d if x["id"] == ident else x for x in liste] if ancienne else [*liste, d]
            await self.base.ecrire_etat("sauvegarde_destinations", liste)
            return d

    async def supprimer_destination(self, ident: str) -> None:
        async with self._verrou_destinations:
            await self.base.ecrire_etat("sauvegarde_destinations", [d for d in await self.destinations() if d["id"] != ident])

    async def tester_destination(self, ident: str) -> str:
        return await sv.essayer(sv.config_destination(await self._destination(ident)), self.racines_dossier)

    async def _deposer(self, d: dict, nom: str, contenu: bytes) -> dict:
        """Envoi vers une destination ; un échec est noté et rendu, jamais propagé aux autres."""
        try:
            cfg = sv.config_destination(d)
            supprimes = await sv.deposer(cfg, self.racines_dossier, nom, contenu)
        except Exception as e:  # noqa: BLE001
            message = str(e) or type(e).__name__
            await self._noter_destination(d["id"], erreur=message)
            self.noter(f"Sauvegarde vers {d['nom']} en échec : {message}", "warning")
            return {"id": d["id"], "nom": d["nom"], "ok": False, "message": message}
        dernier = {"le": maintenant().isoformat(), "fichier": nom, "taille": len(contenu), "supprimes": supprimes}
        # Une copie de la page Appareils ne retarde pas la sauvegarde automatique suivante
        await self._noter_destination(d["id"], erreur=None, **({} if nom.startswith(sv.PREFIXE_APPAREILS) else {"dernier": dernier}))
        support = sv.support(cfg.chemin, self.racines_dossier) if isinstance(cfg, sv.ConfigDossier) else "reseau"
        self.noter(f"Sauvegarde envoyée vers {d['nom']} : {nom} ({len(contenu) // 1024} Ko)"
                   + (f", {len(supprimes)} ancienne(s) supprimée(s)" if supprimes else "")
                   + (" ; attention, ce dossier est sur le disque local, pas sur un NAS" if support == "local" else ""),
                   "warning" if support == "local" else "info")
        return {"id": d["id"], "nom": d["nom"], "ok": True, "support": support}

    async def sauvegarder_vers(self, destinations: list[dict], appareils: bool = False) -> list[dict]:
        """Un seul export de la base, envoyé à toutes les destinations en même temps."""
        if not destinations:
            return []
        async with self._verrou_envoi:
            nom = sv.nom_fichier(maintenant().astimezone(PARIS), appareils)
            contenu = await self.exporter_base()
            return list(await asyncio.gather(*(self._deposer(d, nom, contenu) for d in destinations)))

    async def sauvegarder(self, ident: str | None = None, appareils: bool = False) -> list[dict]:
        """Sauvegarde demandée à la main : une destination, ou toutes celles qui sont actives."""
        if ident:
            return await self.sauvegarder_vers([await self._destination(ident)], appareils)
        actives = [d for d in await self.destinations() if d.get("actif")]
        if not actives:
            raise ValueError("Aucune destination active")
        return await self.sauvegarder_vers(actives, appareils)

    async def sauvegardes_dues(self) -> list[dict]:
        def due(d: dict) -> bool:
            dernier = (d.get("dernier") or {}).get("le")
            # Cinq minutes de marge : la boucle passe toutes les heures, sinon une copie par jour glisserait d'une heure
            ecart = timedelta(hours=int(d.get("frequence_h") or 24)) - timedelta(minutes=5)
            return not dernier or maintenant() - datetime.fromisoformat(dernier) >= ecart
        return [d for d in await self.destinations() if d.get("actif") and due(d)]

    async def boucle_sauvegarde(self) -> None:
        """Sauvegardes automatiques, vérifiées toutes les heures selon la fréquence de chaque destination."""
        while True:
            if self.cfg.page_appareils:  # remises à zéro échues ; bilans à jour si une copie part maintenant
                try:
                    tenir = self.compteur_appareils if await self.sauvegardes_dues() else self.tenir_compteur_appareils
                    for quel in ap.COMPTEURS:
                        await tenir(quel)
                except Exception as e:  # noqa: BLE001 : Home Assistant injoignable, nouvel essai dans une heure
                    log.debug("Compteur des appareils : %s", e)
            try:
                await self.sauvegarder_vers(await self.sauvegardes_dues())
            except Exception as e:  # noqa: BLE001 : export impossible ou base injoignable, nouvel essai dans une heure
                self.noter(f"Sauvegarde automatique en échec : {e}", "warning")
            await asyncio.sleep(3600)

    # ------------------------------------------------------------------ exports InfluxDB / VictoriaMetrics

    async def config_export(self, type_: str) -> exp.ConfigExport:
        return exp.ConfigExport.depuis(type_, (await self.base.lire_etat("exports", {}) or {}).get(type_))

    async def enregistrer_config_export(self, type_: str, donnees: dict) -> exp.ConfigExport:
        tout = await self.base.lire_etat("exports", {}) or {}
        ancienne = tout.get(type_) or {}
        # Secret vide dans le formulaire : on garde celui déjà enregistré
        for k in ("mot_de_passe", "jeton"):
            if not donnees.get(k) and ancienne.get(k) and not donnees.get(f"effacer_{k}"):
                donnees[k] = ancienne[k]
        c = exp.ConfigExport.depuis(type_, donnees)
        tout[type_] = {k: v for k, v in c.__dict__.items() if k != "type"}
        await self.base.ecrire_etat("exports", tout)
        self.noter(f"Export {type_} {'activé' if c.actif else 'désactivé'} ({c.url or 'sans URL'})")
        return c

    async def etat_exports(self) -> dict:
        return await self.base.lire_etat("exports_etat", {}) or {}

    @staticmethod
    def probleme_export(c: exp.ConfigExport, etat: dict | None) -> str | None:
        """Pourquoi un export activé n'envoie rien. Mal configuré, il est sauté à chaque passage : il faut le dire."""
        if not c.actif:
            return None
        if c.erreurs():
            return "réglages incomplets, rien n'est envoyé : " + " ; ".join(c.erreurs())
        resultat = (etat or {}).get("resultat") or "ok"
        return None if resultat == "ok" else resultat

    async def exporter(self, type_: str, complet: bool = False) -> dict:
        """Envoie les données choisies ; la première fois tout l'historique, ensuite les 3 derniers jours."""
        c = await self.config_export(type_)
        if c.erreurs():
            raise ValueError("; ".join(c.erreurs()))
        if not self.prm and not self._pret.is_set():
            raise ValueError("Le numéro du compteur n'est pas encore lu : réessayez dans une minute")
        if type_ == "victoriametrics":
            async with self._verrou_export:  # envoi demandé pendant l'envoi automatique : pas de copie
                return await self._exporter_une_fois(c, complet)
        etats = await self.etat_exports()
        e = etats.get(type_) or {}
        auj = aujourd_hui()
        if complet or not e.get("historique_envoye"):
            debut = await self.base.premier_jour() or auj - timedelta(days=3)
        else:
            debut = auj - timedelta(days=3)
        d0, d1 = exp.jour_depuis(debut), exp.jour_depuis(auj + timedelta(days=1))
        prm = self.prm or ""
        lignes: list[str] = []
        if "jours" in c.donnees:
            lignes += exp.lignes_jours(await self.base.jours(debut, auj), prm)
        if "heures" in c.donnees:
            lignes += exp.lignes_heures(await self.base.horaires(d0, d1), prm)
        if "courbe" in c.donnees:
            lignes += exp.lignes_courbe(await self.base.courbe(d0, d1), prm)
        try:
            async with aiohttp.ClientSession() as s:
                n = await exp.envoyer(s, c, lignes)
            e = {"dernier": maintenant().isoformat(), "resultat": "ok", "lignes": n, "depuis": debut.isoformat(),
                 "historique_envoye": True}
        except Exception as err:  # noqa: BLE001
            e = {**e, "dernier": maintenant().isoformat(), "resultat": f"échec : {err}"}
            self.noter(f"Export {type_} en échec : {err}", "warning")
        etats[type_] = e
        await self.base.ecrire_etat("exports_etat", etats)
        return e

    async def _exporter_une_fois(self, c: exp.ConfigExport, complet: bool) -> dict:
        """VictoriaMetrics garde toutes les copies d'un point : chaque point part une seule fois, quand il est terminé.
        `complet` : les séries de ce compteur sont effacées, puis tout l'historique est renvoyé."""
        etats = await self.etat_exports()
        e = dict(etats.get(c.type) or {})
        cible = f"{c.url}|{c.base}|{self.prm or ''}"
        if e.get("cible", cible) != cible:
            jusqua: dict[str, str] = {}  # autre serveur, base ou compteur : tout l'historique
        elif "jusqua" in e:
            jusqua = dict(e["jusqua"])
        else:  # avant la 3.0.0, les 3 derniers jours étaient renvoyés à chaque fois : reprise après le dernier envoi
            jusqua = dict.fromkeys(c.donnees, e["dernier"]) if e.get("historique_envoye") and e.get("dernier") else {}

        async def noter(**champs: Any) -> None:
            e.update(champs, dernier=maintenant().isoformat(), cible=cible, jusqua=jusqua)
            etats[c.type] = e
            await self.base.ecrire_etat("exports_etat", etats)

        # Sans relevé récent (Home Assistant arrêté), les points suivants attendent le rattrapage
        derniers = [r[0] for g in (*self.correspondance, "east") if (r := await self.base.dernier_releve(g))]
        dernier = min(maintenant(), max(derniers)) if derniers else None
        premier = await self.base.premier_jour()
        n, depuis = 0, aujourd_hui()
        try:
            async with aiohttp.ClientSession() as s:
                if complet and premier and dernier:
                    await exp.effacer(s, c, self.prm or "")
                    for d in c.donnees:
                        jusqua.pop(d, None)
                    await noter(resultat="échec : envoi interrompu", lignes=0)  # remplacé à la fin de l'envoi
                for d in c.donnees if premier and dernier else ():
                    apres = datetime.fromisoformat(jusqua[d]) if d in jusqua else None
                    limite = dernier - exp.ATTENTE[d]
                    if apres and limite <= apres:
                        continue
                    debut = apres.astimezone(PARIS).date() - timedelta(days=1) if apres else premier
                    d0, d1 = exp.jour_depuis(debut), exp.jour_depuis(aujourd_hui() + timedelta(days=1))
                    points = (await self.base.jours(debut, aujourd_hui()) if d == "jours" else
                              await self.base.horaires(d0, d1) if d == "heures" else await self.base.courbe(d0, d1))
                    lignes = {"jours": exp.lignes_jours, "heures": exp.lignes_heures, "courbe": exp.lignes_courbe}[d](
                        exp.selection(d, points, apres, limite), self.prm or "")
                    n += await exp.envoyer(s, c, lignes)
                    depuis = min(depuis, apres.astimezone(PARIS).date() if apres else premier)
                    jusqua[d] = limite.isoformat()
            await noter(resultat="ok", lignes=n, depuis=depuis.isoformat(), historique_envoye=True)
        except Exception as err:  # noqa: BLE001
            await noter(resultat=f"échec : {err}")
            self.noter(f"Export {c.type} en échec : {err}", "warning")
        return e

    async def boucle_exports(self) -> None:
        while True:
            await asyncio.sleep(60)
            if not self.prm and not self._pret.is_set():
                continue  # Home Assistant arrêté : tout partirait sans numéro de compteur
            for t in exp.TYPES_EXPORT:
                try:
                    c = await self.config_export(t)
                    if not c.actif or c.erreurs() or self.import_en_cours:
                        continue
                    dernier = (await self.etat_exports()).get(t, {}).get("dernier")
                    if dernier and maintenant() - datetime.fromisoformat(dernier) < timedelta(minutes=c.intervalle):
                        continue
                    await self.exporter(t)
                except Exception:  # noqa: BLE001
                    log.exception("export %s", t)

    # ------------------------------------------------------------------ publication

    @property
    def nom_capteur(self) -> str:
        if self.cfg.nom_capteur:
            n = self.cfg.nom_capteur
            return n if n.startswith("sensor.") else f"sensor.{n}"
        return f"sensor.tic_linky_{self.prm or 'inconnu'}_consumption"

    @property
    def nom_capteur_jour(self) -> str:
        """Journée en cours : sensor.tic_linky_<PRM>_today, à côté du capteur de consommation."""
        return f"{self.nom_capteur.removesuffix('_consumption')}_today"

    async def etat_aujourdhui(self) -> tuple[float, dict[str, Any]] | None:
        """(état, attributs) de la journée en cours ; None sans relevé depuis minuit. Capteur à part : mis à jour toutes
        les 5 minutes, il évite de réécrire à chaque fois tout l'historique de la carte dans la base de Home Assistant."""
        auj = aujourd_hui()
        r = next(iter(await self.base.jours(auj, auj)), None)
        if not r or r["total_kwh"] is None:
            return None
        return round(r["total_kwh"], 2), attributs_jour(r, self.prm or "")

    async def jours_modele(self, debut: date, fin: date) -> dict[date, Jour]:
        out = {}
        for r in await self.base.jours(debut, fin):
            out[r["jour"]] = Jour(
                r["jour"], r["total_kwh"], r["hc_kwh"], r["hp_kwh"], r["detail"] or {}, r["cout"], r["cout_hc"],
                r["cout_hp"], r["couleur"], r["source_couleur"], r["pmax_va"], r["pmax_heure"], r["complet"],
            )
        return out

    async def periodes_en_cours(self) -> dict[str, Any]:
        """Semaine, mois et année en cours, pour les tuiles de l'accueil."""
        auj = aujourd_hui()
        return periodes_en_cours(await self.jours_modele(date(auj.year - 2, 1, 1), auj), auj)

    async def attributs_carte(self) -> tuple[float, dict[str, Any]]:
        auj = aujourd_hui()
        jours = await self.jours_modele(date(auj.year - 2, 1, 1), auj)
        d0, _ = bornes_jour(auj - timedelta(days=9))
        _, d1 = bornes_jour(auj)
        demis = [
            DemiHeure(r["debut"], r["kwh"], r["w_ccasn"], r["tarif"], r["couleur"], r["cout"])
            for r in await self.base.courbe(d0, d1)
        ]
        return construire_attributs(
            jours, auj, prm=self.prm or "", nb_jours=self.cfg.nb_jours,
            puissance_souscrite_kva=self.puissance_kva, demi_heures=demis, version=__version__,
        )

    async def publier(self) -> None:
        if not self.ha.connecte.is_set():  # source Zigbee2MQTT sans Home Assistant : rien à publier ici
            return
        if self.cfg.publier_capteur and self.prm:
            etat, attributs = await self.attributs_carte()
            try:
                jour = await self.etat_aujourdhui()
                if jour:
                    await self.ha.ecrire_etat(self.nom_capteur_jour, *jour)
                await self.ha.ecrire_etat(self.nom_capteur, etat, {**attributs, "today_entity": self.nom_capteur_jour})
            except ErreurHA as e:
                self.noter(str(e), "erreur")
        if self.cfg.publier_statistiques:
            await self.publier_statistiques()

    def serie_statistique(self, couleur: str, tarif: str) -> tuple[str, str]:
        """Identifiant et libellé d'une série : « bleu_hc » / « Bleu HC » en Tempo, « hc » / « HC » ou « base » / « Base »."""
        if self.option == "BASE":
            return "base", "Base"
        if self.option == "HC":
            return tarif.lower(), tarif
        return f"{NOMS_COULEURS[couleur]}_{tarif.lower()}", f"{couleur.capitalize()} {tarif}"

    async def publier_statistiques(self) -> None:
        """Statistiques externes linky_tic:conso_<couleur>_<hc|hp> et linky_tic:cout_<couleur>_<hc|hp>."""
        depuis_txt = await self.base.lire_etat("statistiques_jusqua")
        depuis = (datetime.fromisoformat(depuis_txt) - timedelta(days=2)) if depuis_txt else ORIGINE_STATISTIQUES
        cumuls = await self.base.cumul_horaire(depuis)
        dernier = None
        for (couleur, tarif), lignes in cumuls.items():
            nom, libelle_serie = self.serie_statistique(couleur, tarif)
            for genre, unite, champ_somme, libelle in (
                ("conso", "kWh", 2, "Consommation"),
                ("cout", "EUR", 4, "Coût"),
            ):
                meta = {
                    "has_mean": False,
                    "mean_type": 0,
                    "has_sum": True,
                    "name": f"Linky TIC {libelle} {libelle_serie}",
                    "source": "linky_tic",
                    "statistic_id": f"linky_tic:{genre}_{nom}",
                    "unit_of_measurement": unite,
                    # Toujours présent : None (monnaie, sans classe d'unité) doit être explicite, sinon HA signale
                    # « import_statistics called without specifying unit_class » (refusé à partir de HA 2026.11)
                    "unit_class": "energy" if unite == "kWh" else None,
                }
                stats = [
                    {"start": l[0].isoformat(), "state": round(l[champ_somme], 4), "sum": round(l[champ_somme], 4)}
                    for l in lignes
                ]
                for i in range(0, len(stats), 2000):
                    await self.ha.importer_statistiques(meta, stats[i : i + 2000])
            if lignes:
                dernier = max(dernier or lignes[-1][0], lignes[-1][0])
        if dernier:
            await self.base.ecrire_etat("statistiques_jusqua", dernier.isoformat())

    # ------------------------------------------------------------------ état pour l'interface

    def jours_a_venir(self, nombre: int = 14) -> list[dict[str, Any]]:
        """Couleur publiée, rouge annoncé (signal PP) ou couleurs encore possibles des prochains jours ; vide hors Tempo."""
        d = lambda cle: (self.signaux.get(cle) or {}).get("donnees")  # noqa: E731
        return sg.jours_a_venir(d("tempo"), d("pp"), aujourd_hui(), nombre) if self.tempo and d("tempo") else []

    def rouges_a_placer(self) -> dict[str, Any] | None:
        d = lambda cle: (self.signaux.get(cle) or {}).get("donnees")  # noqa: E731
        return sg.rouges_a_placer(d("tempo"), d("pp"), aujourd_hui()) if self.tempo and d("tempo") else None

    def _couleur_rte_du_jour(self) -> str | None:
        """Couleur publiée par RTE pour le jour Tempo en cours, si le compteur (STGE, LTARF, Eco-Devices) ne la donne pas."""
        if not self.tempo:
            return None
        j = jour_tempo(maintenant())
        calendrier = ((self.signaux.get("tempo") or {}).get("donnees") or {}).get("calendrier") or {}
        return self.rte_couleurs.get(j) or calendrier.get(j.isoformat())

    def resume_instantane(self) -> dict[str, Any]:
        def v(g):
            return self.instantane.get(g, {}).get("etat")

        s = decoder_stge(v("stge"))
        ltarf = lire_ltarf(v("ltarf"))
        t_demain = self._teleinfo_demain
        lue = t_demain[1] if t_demain and self.tempo and t_demain[0] == jour_tempo(maintenant()) else None
        demain, source_demain = couleur_demain(s, self.rte_couleurs, maintenant(), lue)
        return {
            "prm": self.prm,
            "prm_factice": self.masque.factice,
            "puissance_souscrite_kva": self.puissance_kva,
            "sinsts_va": self.num("sinsts", v("sinsts")),
            "ltarf": v("ltarf"),
            "tarif_en_cours": {"couleur": ltarf[0], "tarif": ltarf[1]} if ltarf else None,
            "ngtf": v("ngtf"),
            "couleur_jour": (s.couleur_jour if s else None) or (ltarf[0] if ltarf else None) or self._couleur_rte_du_jour(),
            "couleur_demain": demain,
            "couleur_demain_source": source_demain,
            "rouge_annonce": sg.rouge_annonce(self.jours_a_venir(), aujourd_hui()) if self.tempo else None,
            "stge": s.__dict__ if s else None,
            "smaxsn_va": self.num("smaxsn", v("smaxsn")),
            "ccasn_w": self.num("ccasn", v("ccasn")),
            "index": {g: self.num(g, v(g)) for g in self.cfg.correspondance},
            "east": self.num("east", v("east")),
            "eait": self.num("eait", v("eait")),
            "taux_charge": pu.taux_charge(self.num("sinsts", v("sinsts")), self.puissance_kva),
            "capteur": self.nom_capteur,
            "ha_connecte": self.ha.connecte.is_set(),
            "source": self.cfg.source,
            "option": self.option,
            "option_forcee": self.cfg.option_tarifaire != "auto",
            "autonome": self.cfg.autonome,
            "page_appareils": self.cfg.page_appareils,
            "configure": self.cfg.configure,
            "source_etat": self.source_etat,
            "tic_en_ligne": self.tic_en_ligne(),
            "puissance_figee": self.puissance_figee(),
            "tic_probleme": self.tic_probleme(),
            "tic_derniere": (maintenant() if self.cfg.mode_demo else self.derniere_tic).isoformat() if (self.derniere_tic or self.cfg.mode_demo) else None,
            "import_en_cours": self.import_en_cours,
            "version": __version__,
            "maj": versions.retard(__version__, self.versions_publiees),
            "firmware": fw.resume(self.firmware, self.firmwares_publies, self.option),
            "mode_demo": self.cfg.mode_demo,
        }
