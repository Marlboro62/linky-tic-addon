"""Notifications Home Assistant : alertes calculées à partir des informations de l'add-on, envoyées une seule fois.

Chaque alerte porte une clé unique (par exemple « rouge:2026-12-10 ») : elle n'est envoyée qu'une fois, même si
la vérification tourne toutes les 5 minutes."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timedelta
from typing import Any

from .tarifs import PARIS, jour_tempo

ALERTES = {
    "rouge_demain": "Jour Tempo ROUGE demain",
    "rouge_j2": "Jour ROUGE annoncé dans 2 jours ou plus (signal PP de RTE)",
    "blanc_demain": "Jour Tempo BLANC demain",
    "pp_demain": "Jour PP (période de pointe) demain",
    "ejp_demain": "Jour EJP demain",
    "ecowatt": "EcoWatt orange ou rouge (aujourd'hui ou demain)",
    "mensualite": "Mois en dépassement de la mensualité",
    "puissance": "Puissance proche de la puissance souscrite",
    "tic_hors_ligne": "ZLinky muet (TIC hors ligne)",
    "puissance_figee": "Puissance instantanée figée",
}
DEFAUT = {"rouge_demain": True, "rouge_j2": True, "blanc_demain": False, "pp_demain": True, "ejp_demain": False, "ecowatt": True,
          "mensualite": True, "puissance": True, "tic_hors_ligne": True,
          "puissance_figee": True}


JOURS_MIN_MENSUALITE = 7
TIC_SILENCE = timedelta(minutes=15)  # sans valeur du ZLinky depuis ce délai : TIC hors ligne


@dataclass
class ConfigNotif:
    actif: bool = False
    service: str = "persistent_notification.create"  # ou notify.mobile_app_…
    alertes: dict[str, bool] = field(default_factory=lambda: dict(DEFAUT))
    seuil_puissance: int = 90  # % de la puissance souscrite

    @classmethod
    def depuis(cls, d: Mapping[str, Any] | None) -> ConfigNotif:
        d = dict(d or {})
        c = cls()
        c.actif = bool(d.get("actif", False))
        s = str(d.get("service") or c.service).strip()
        c.service = s if "." in s else c.service
        c.alertes = {k: bool((d.get("alertes") or {}).get(k, v)) for k, v in DEFAUT.items()}
        try:
            c.seuil_puissance = max(50, min(120, int(d.get("seuil_puissance") or 90)))
        except (TypeError, ValueError):
            pass
        return c

    def public(self) -> dict[str, Any]:
        return {**asdict(self), "libelles": ALERTES}


@dataclass
class Alerte:
    cle: str
    titre: str
    message: str


def _jour_fr(j: date) -> str:
    noms = ("lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche")
    mois = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre",
            "novembre", "décembre")
    return f"{noms[j.weekday()]} {j.day} {mois[j.month - 1]}"


def _tic_muette(derniere: str | None, maintenant: datetime, demarrage: datetime | None) -> Alerte | None:
    """Alerte après TIC_SILENCE sans valeur : une coupure brève (redémarrage de Home Assistant ou du broker MQTT)
    n'est pas une panne. Si rien n'a jamais été reçu, le silence se compte depuis le démarrage de l'add-on."""
    depuis = datetime.fromisoformat(derniere) if derniere else demarrage
    if depuis is None or maintenant - depuis <= TIC_SILENCE:
        return None
    local = depuis.astimezone(PARIS)
    quand = f"le {_jour_fr(local.date())} à {local.hour} h {local.minute:02d}"
    texte = f"Aucune valeur du compteur depuis {quand}" if derniere else f"Aucune valeur du compteur reçue depuis le démarrage de l'add-on, {quand}"
    return Alerte(f"tic:{derniere or local.date()}", "📡 ZLinky muet", f"{texte} : vérifiez le ZLinky et Zigbee2MQTT.")


def evaluer(cfg: ConfigNotif, c: Mapping[str, Any], aujourdhui: date, maintenant: datetime,
            demarrage: datetime | None = None) -> list[Alerte]:
    """c : contenu de l'export MQTT (enrichi) : instantane, mensuel, reseau/… ; demarrage : celui de l'add-on."""
    a, out = cfg.alertes, []
    demain = aujourdhui + timedelta(days=1)
    inst = c.get("instantane") or {}
    couleur = inst.get("couleur_demain")
    # « Demain » du compteur : le jour Tempo suivant, qui commence à 6 h. De minuit à 6 h, c'est déjà la date du jour.
    suivant = jour_tempo(maintenant) + timedelta(days=1)
    quand = "demain" if suivant > aujourdhui else "aujourd'hui à partir de 6 h"
    if couleur == "ROUGE" and a.get("rouge_demain"):
        out.append(Alerte(f"rouge:{suivant}", f"🔴 Jour Tempo ROUGE {quand}",
                          f"{_jour_fr(suivant).capitalize()} est un jour ROUGE : heures pleines de 6 h à 22 h au tarif le plus élevé."))
    if couleur == "BLANC" and a.get("blanc_demain"):
        out.append(Alerte(f"blanc:{suivant}", f"⚪ Jour Tempo BLANC {quand}", f"{_jour_fr(suivant).capitalize()} est un jour BLANC."))
    ra = inst.get("rouge_annonce") or {}
    if a.get("rouge_j2") and (ra.get("dans") or 0) >= 2:
        d = date.fromisoformat(ra["jour"])
        out.append(Alerte(f"rouge_annonce:{d}", f"🔴 Jour ROUGE annoncé {_jour_fr(d)}",
                          f"RTE a signalé {_jour_fr(d)} comme jour de pointe (PP), donc jour rouge Tempo. "
                          "La couleur officielle sera publiée la veille."))
    pp = c.get("reseau/pp") or {}
    if a.get("pp_demain") and any(j.get("jour") == demain.isoformat() and j.get("statut") == "pp" for j in pp.get("jours") or []):
        out.append(Alerte(f"pp:{demain}", "⚡ Jour PP demain",
                          f"RTE a signalé demain ({_jour_fr(demain)}) comme jour de pointe (PP) : de 7 h à 10 h et de 17 h à 20 h."))
    ejp = c.get("reseau/ejp") or {}
    if a.get("ejp_demain") and ejp.get("demain") is True:
        out.append(Alerte(f"ejp:{demain}", "⚡ Jour EJP demain", f"Demain ({_jour_fr(demain)}) est un jour EJP : pointe mobile de 7 h à 1 h."))
    eco = c.get("reseau/ecowatt") or {}
    if a.get("ecowatt"):
        for j in eco.get("jours") or []:
            if j.get("jour") in (aujourdhui.isoformat(), demain.isoformat()) and (j.get("niveau") or 0) >= 2 and j.get("publie", True):
                d = date.fromisoformat(j["jour"])
                n = "orange (système tendu)" if j["niveau"] == 2 else "rouge (coupures possibles)"
                out.append(Alerte(f"ecowatt:{d}:{j['niveau']}", f"🗼 EcoWatt {n.split(' ')[0]}",
                                  f"Signal EcoWatt {n} {_jour_fr(d)} : réduisez votre consommation aux heures signalées."))
    m = c.get("mensuel") or {}
    # Pas avant 7 jours de données : en début de mois, l'estimation repose sur trop peu de jours (un jour rouge
    # suffit à la gonfler)
    if a.get("mensualite") and m.get("statut") == "depassement" and m.get("mois") and (m.get("jours_donnees") or 0) >= JOURS_MIN_MENSUALITE:
        out.append(Alerte(f"mensualite:{str(m['mois'])[:7]}", "💶 Mensualité dépassée ce mois-ci",
                          f"Estimation du mois : {m.get('total', 0):.2f} € pour une mensualité de {m.get('mensualite') or 0:.2f} € "
                          f"(écart {m.get('ecart', 0):+.2f} €)."))
    # Maximum du jour (SMAXSN) plutôt que la seule valeur instantanée : un pic bref entre deux vérifications compte
    va = max((v for v in (inst.get("sinsts_va"), inst.get("smaxsn_va")) if v), default=None)
    kva = inst.get("puissance_souscrite_kva")
    if a.get("puissance") and va and kva and va >= cfg.seuil_puissance / 100 * kva * 1000:
        out.append(Alerte(f"puissance:{aujourdhui}", "🔌 Puissance proche de la limite",
                          f"Jusqu'à {va:.0f} VA appelés aujourd'hui, soit {va / (kva * 10):.0f} % de vos {kva:g} kVA : "
                          f"le compteur peut couper au-delà."))
    if a.get("tic_hors_ligne") and inst.get("tic_en_ligne") is False:
        muette = _tic_muette(inst.get("tic_derniere"), maintenant, demarrage)
        if muette:
            out.append(muette)
    if a.get("puissance_figee") and (depuis := inst.get("puissance_figee")):
        out.append(Alerte(f"figee:{depuis}", "📡 Puissance instantanée figée",
                          "Les index avancent, mais la puissance ne change plus : reconfigurez le ZLinky dans Zigbee2MQTT ou ZHA."))
    return out


def appel(cfg: ConfigNotif, alerte: Alerte) -> tuple[str, str, dict[str, Any]]:
    """(domaine, service, données) de l'appel de service Home Assistant."""
    domaine, service = cfg.service.split(".", 1)
    donnees: dict[str, Any] = {"title": alerte.titre, "message": alerte.message}
    if domaine == "persistent_notification":
        donnees["notification_id"] = "linky_tic_" + alerte.cle.split(":")[0]
    return domaine, service, donnees
