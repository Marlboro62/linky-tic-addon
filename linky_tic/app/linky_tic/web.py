"""Interface web (ingress) : API JSON et fichiers statiques."""

from __future__ import annotations

import asyncio
import json
import logging
import tempfile
from datetime import date, datetime, timedelta
from importlib import resources
from pathlib import Path
from typing import Any

from aiohttp import web

import aiohttp
import socket

from . import __version__
from . import configuration as conf
from . import exports as exp
from . import jc144
from . import capteurs as cap
from . import mqtt_export as mq
from . import sauvegarde as sv
from . import signaux as sg
from .acces import Acces
from .appareils import COMPTEURS, JOURS_MAX
from .decoupage import bornes_jour
from .droits import ADMIN, Droits
from .facturation import Taux, abonnement_ttc, detail, kwh_ttc, taux_du
from .ha import ErreurHA
from .mensuel import Contrat, abonnement_du, ajouter_mois, bilan_periode, contrat_du, fin_de_periode
from .prix import LignePrix
from .service import Service, aujourd_hui
from .tarifs import COULEURS, PARIS, TARIFS

log = logging.getLogger(__name__)
STATIQUES = resources.files("linky_tic") / "web"
TYPES = {".html": "text/html", ".js": "application/javascript", ".css": "text/css", ".svg": "image/svg+xml"}


def _json_defaut(o: Any) -> Any:
    if isinstance(o, (date, datetime)):
        return o.isoformat()
    raise TypeError(type(o).__name__)


def repondre(donnees: Any, status: int = 200) -> web.Response:
    return web.Response(
        text=json.dumps(donnees, default=_json_defaut, ensure_ascii=False),
        status=status,
        content_type="application/json",
    )


def _date(req: web.Request, cle: str, defaut: date) -> date:
    v = req.query.get(cle)
    if not v:
        return defaut
    try:
        return date.fromisoformat(v)
    except ValueError:
        raise web.HTTPBadRequest(text=f"Date invalide : {cle}={v}") from None


def _selection(corps: dict) -> list[int] | None:
    sel = corps.get("selection")
    if sel is None:
        return None
    try:
        return [int(i) for i in sel]
    except (TypeError, ValueError):
        raise web.HTTPBadRequest(text="selection : liste d'indices attendue") from None


def application(service: Service) -> web.Application:
    async def notif_lire(req: web.Request) -> web.Response:
        etat = await service.base.lire_etat("notifications", {}) or {}
        return repondre({**(await service.config_notifications()).public(), "envoyees": (etat.get("envoyees") or [])[-10:]})

    async def notif_enregistrer(req: web.Request) -> web.Response:
        return repondre((await service.enregistrer_notifications(await req.json())).public())

    async def notif_tester(req: web.Request) -> web.Response:
        try:
            return repondre({"ok": True, "message": await service.tester_notification()})
        except Exception as e:  # noqa: BLE001
            return repondre({"ok": False, "message": f"Échec : {e}"})

    async def notif_services(req: web.Request) -> web.Response:
        """Services de notification proposés : persistent_notification.create et les notify.* de Home Assistant."""
        services = ["persistent_notification.create"]
        commande = getattr(service.ha, "commande", None)
        if commande and service.ha.connecte.is_set():
            try:
                tous = await commande("get_services", delai=20)
                services += sorted(f"notify.{s}" for s in (tous or {}).get("notify", {}))
            except Exception:  # noqa: BLE001
                log.debug("get_services", exc_info=True)
        return repondre(services)

    async def puissance_analyse(req: web.Request) -> web.Response:
        if await service.triphase():
            return repondre({"triphase": True})
        return repondre(await service.analyser_puissance())

    async def reglages_lire(req: web.Request) -> web.Response:
        return repondre(await service.reglages())

    async def reglages_enregistrer(req: web.Request) -> web.Response:
        try:
            return repondre(await service.enregistrer_reglages(await req.json()))
        except ValueError as e:
            raise web.HTTPBadRequest(text=str(e)) from None

    def _hors_ha() -> None:
        if not service.cfg.autonome:
            raise web.HTTPForbidden(text="Dans l'add-on, ces réglages se font dans l'onglet Configuration de Home Assistant")

    async def configuration_lire(req: web.Request) -> web.Response:
        return repondre({**conf.public(conf.lire(service.cfg.chemin_options)), "autonome": service.cfg.autonome,
                         "configure": service.cfg.configure})

    async def configuration_enregistrer(req: web.Request) -> web.Response:
        _hors_ha()
        try:
            valeurs = conf.valider(await req.json(), conf.lire(service.cfg.chemin_options))
        except ValueError as e:
            return repondre({"ok": False, "message": str(e)})
        conf.enregistrer(service.cfg.chemin_options, valeurs)
        service.noter("Configuration enregistrée : redémarrage de Linky TIC pour l'appliquer")
        service.redemarrer()
        return repondre({"ok": True, "message": "Enregistré : Linky TIC redémarre (quelques secondes)."})

    async def configuration_tester_mqtt(req: web.Request) -> web.Response:
        _hors_ha()
        try:
            return repondre({"ok": True, "message": await conf.tester_mqtt(await req.json(), conf.lire(service.cfg.chemin_options))})
        except Exception as e:  # noqa: BLE001
            return repondre({"ok": False, "message": f"Échec : {e or type(e).__name__}"})

    async def configuration_tester_ha(req: web.Request) -> web.Response:
        _hors_ha()
        d = await req.json()
        jeton = d.get("ha_jeton") or conf.lire(service.cfg.chemin_options).get("ha_jeton") or ""
        try:
            return repondre({"ok": True, "message": await conf.tester_ha(str(d.get("ha_url") or ""), jeton)})
        except Exception as e:  # noqa: BLE001
            return repondre({"ok": False, "message": f"Échec : {e or type(e).__name__}"})

    async def sante(req: web.Request) -> web.Response:
        """Watchdog du Supervisor : l'interface répond et la base aussi (sinon 503, l'add-on est relancé)."""
        try:
            ping = getattr(service.base, "ping", None)
            if ping:
                await asyncio.wait_for(ping(), timeout=10)
        except Exception as e:  # noqa: BLE001
            return web.json_response({"ok": False, "erreur": str(e) or type(e).__name__}, status=503)
        return web.json_response({"ok": True, "tic_en_ligne": service.tic_en_ligne(), "version": __version__})

    acces = Acces(service.cfg)
    app = web.Application(client_max_size=500 * 1024 * 1024,
                          middlewares=[acces.middleware(), Droits(service).middleware()])  # archive EDF, export de la base à restaurer
    taches: set[asyncio.Task] = set()

    def en_fond(coro) -> None:
        t = asyncio.create_task(coro)
        taches.add(t)
        t.add_done_callback(taches.discard)

    async def statique(req: web.Request) -> web.Response:
        nom = req.match_info.get("nom") or "index.html"
        if "/" in nom or "\\" in nom or nom.startswith("."):
            raise web.HTTPNotFound()
        f = STATIQUES / nom
        if not f.is_file():
            raise web.HTTPNotFound()
        ext = "." + nom.rsplit(".", 1)[-1]
        corps = f.read_bytes()
        if nom == "index.html":
            # Adresse propre à la version : un navigateur ou un proxy qui ignore « no-cache » garderait sinon l'ancien
            # script avec la nouvelle page
            for lien in (b'href="style.css"', b'src="app.js"'):
                corps = corps.replace(lien, lien[:-1] + f'?v={__version__}"'.encode())
        return web.Response(body=corps, content_type=TYPES.get(ext, "application/octet-stream"),
                            headers={"Cache-Control": "no-cache"})

    async def etat(req: web.Request) -> web.Response:
        donnees = {
            **service.resume_instantane(),
            "releves": await service.base.compter(),
            "taille_base": await service.base.taille() if hasattr(service.base, "taille") else None,
            "import_initial": await service.base.lire_etat("import_initial"),
            "statistiques_jusqua": await service.base.lire_etat("statistiques_jusqua"),
            "historique_med": await service.bilan_med(),
            "journal": service.journal[-60:][::-1],
            "aujourd_hui": aujourd_hui(),
            "fete": sg.texte_fete(aujourd_hui()),
            "lecture_seule": not req[ADMIN],
        }
        if not req[ADMIN]:  # journal et source (adresse du broker) : pour l'administrateur
            donnees.update(journal=[], source_etat=None)
        return repondre(donnees)

    async def jours(req: web.Request) -> web.Response:
        fin = _date(req, "fin", aujourd_hui())
        debut = _date(req, "debut", fin - timedelta(days=30))
        if fin >= aujourd_hui() and req.query.get("direct"):
            try:
                await service.rafraichir_aujourdhui()
            except Exception:  # noqa: BLE001 : les jours déjà calculés restent servis
                log.exception("recalcul de la journée en cours")
        return repondre(await service.base.jours(debut, fin))

    async def courbe(req: web.Request) -> web.Response:
        j = _date(req, "jour", aujourd_hui() - timedelta(days=1))
        d0, d1 = bornes_jour(j)
        return repondre({"jour": j, "points": await service.base.courbe(d0, d1),
                         "jour_detail": (await service.base.jours(j, j) or [None])[0]})

    async def capteur_carte(req: web.Request) -> web.Response:
        e, a = await service.attributs_carte()
        return repondre({"entite": service.nom_capteur, "etat": e, "attributs": a,
                         "periodes": await service.periodes_en_cours()})

    async def prix(req: web.Request) -> web.Response:
        lignes = await service.base.lignes_prix()
        grilles: dict[str, dict] = {}
        for l in lignes:
            g = grilles.setdefault(l["debut"].isoformat(), {c: {t: None for t in TARIFS} for c in COULEURS})
            g[l["couleur"]][l["tarif"]] = l["prix"]
        abos = {d.isoformat(): m for d, m in await service.base.abonnements()}
        dates = sorted(set(grilles) | set(abos), reverse=True)
        return repondre([{"debut": d, "prix": grilles.get(d), "abonnement": abos.get(d)} for d in dates])

    async def prix_ajouter(req: web.Request) -> web.Response:
        """Grille datée saisie à la main : six prix du kWh et/ou l'abonnement mensuel, TTC ou HT (facture).

        En HT, les taxes en vigueur à la date de début (accise, TVA) sont ajoutées ; la CTA mensuelle s'ajoute à l'abonnement.
        """
        corps = await req.json()

        def num(v: Any) -> float | None:
            v = str(v if v is not None else "").strip().replace(",", ".")
            return float(v) if v else None

        try:
            debut = date.fromisoformat(corps["debut"])
            prix = {(c, t): num((corps.get("prix") or {}).get(c, {}).get(t)) for c in COULEURS for t in TARIFS}
            abo, cta = num(corps.get("abonnement")), num(corps.get("cta")) or 0.0
        except (KeyError, ValueError, TypeError, AttributeError):
            raise web.HTTPBadRequest(text="Date de début ou montant illisible") from None
        if not service.tempo:
            # Base ou HC/HP : un ou deux prix (colonne Bleu), repris pour toutes les « couleurs »
            hc, hp = prix[("BLEU", "HC")], prix[("BLEU", "HP")]
            if service.option == "BASE":
                hc = hp = hp if hp is not None else hc
            prix = {(c, t): (hc if t == "HC" else hp) for c in COULEURS for t in TARIFS}
        remplis = [v for v in prix.values() if v is not None]
        if remplis and len(remplis) < len(prix):
            raise web.HTTPBadRequest(text="Grille incomplète : les six prix du kWh, ou aucun (abonnement seul)")
        if not remplis and abo is None:
            raise web.HTTPBadRequest(text="Indiquez les six prix du kWh, l'abonnement, ou les deux")
        ht = bool(corps.get("ht"))
        t = taux_du(await service.base.taux(), debut)
        if remplis:
            if ht:
                prix = {k: kwh_ttc(v, t) for k, v in prix.items()}
            if any(v < 0 or v > 5 for v in prix.values()):
                raise web.HTTPBadRequest(text="Prix hors limites (0 à 5 €/kWh TTC)")
            await service.base.enregistrer_prix([LignePrix(debut, c, tf, v) for (c, tf), v in prix.items()])
        if abo is not None:
            if ht:
                abo = abonnement_ttc(abo, cta, t)
            if not 0 <= abo <= 1000:
                raise web.HTTPBadRequest(text="Abonnement hors limites")
            await service.base.enregistrer_abonnement(debut, abo)
        quoi = []
        if remplis:
            quoi.append("prix du kWh")
        if abo is not None:
            quoi.append(f"abonnement {abo:.2f} €/mois")
        quoi = " et ".join(quoi)
        service.noter(f"Grille du {debut:%d/%m/%Y} enregistrée ({quoi}{', convertie depuis le HT' if ht else ''})")
        en_fond(service.recalculer_tout())
        return repondre({"ok": True, "prix": {c: {tf: prix[(c, tf)] for tf in TARIFS} for c in COULEURS} if remplis else None,
                         "abonnement": abo})

    async def prix_supprimer(req: web.Request) -> web.Response:
        try:
            debut = date.fromisoformat(req.match_info["debut"])
        except ValueError:
            raise web.HTTPBadRequest() from None
        await service.base.supprimer_prix(debut)
        await service.base.supprimer_abonnement(debut)
        service.noter(f"Grille du {debut:%d/%m/%Y} supprimée")
        en_fond(service.recalculer_tout())
        return repondre({"ok": True})

    async def mois(req: web.Request) -> web.Response:
        auj = aujourd_hui()
        debut = _date(req, "debut", date(auj.year, 1, 1))
        premier = date(debut.year, debut.month, 1)
        fin_periode = fin_de_periode(debut)
        # L'année précédente aussi : les mois à venir sont estimés au coût du même mois un an avant
        lignes = await service.base.jours(ajouter_mois(premier, -12), max(ajouter_mois(premier, 12), fin_periode))
        contrats, abonnements = await service.base.contrats(), await service.base.abonnements()
        arrivee = await service.arrivee()
        compte = max(debut, min(arrivee or debut, fin_periode))  # premier jour compté
        bilan = bilan_periode({r["jour"]: r for r in lignes}, contrats, debut, auj, abonnements, arrivee)

        def abo(jour: date) -> float | None:
            a = abonnement_du(abonnements, jour)
            if a is not None:
                return a
            c = contrat_du(contrats, jour)
            return c.abonnement if c else None

        # Jours de la période de facturation (à partir du jour exact de début, par exemple le 13/10), jusqu'à hier
        bilan["facturation"] = detail([r for r in lignes if compte <= r["jour"] <= fin_periode and r["jour"] < auj], abo,
                                      await service.base.taux())
        bilan["facturation_debut"], bilan["facturation_fin"] = compte, min(fin_periode, auj - timedelta(days=1))
        return repondre(bilan)

    async def taux_liste(req: web.Request) -> web.Response:
        return repondre([t.__dict__ for t in reversed(await service.base.taux())])

    async def taux_ajouter(req: web.Request) -> web.Response:
        c = await req.json()
        try:
            num = lambda k: float(str(c[k]).replace(",", "."))  # noqa: E731
            t = Taux(date.fromisoformat(c["debut"]), num("accise"), num("tva"), num("tva_abonnement"))
        except (KeyError, ValueError, TypeError):
            raise web.HTTPBadRequest(text="Date, accise (c€/kWh HT) et taux de TVA (%) attendus") from None
        if not (0 <= t.accise <= 50 and 0 <= t.tva <= 50 and 0 <= t.tva_abonnement <= 50):
            raise web.HTTPBadRequest(text="Taux hors limites")
        await service.base.enregistrer_taux(t)
        service.noter(f"Taux de taxes du {t.debut:%d/%m/%Y} enregistrés")
        return repondre({"ok": True})

    async def taux_supprimer(req: web.Request) -> web.Response:
        try:
            await service.base.supprimer_taux(date.fromisoformat(req.match_info["debut"]))
        except ValueError:
            raise web.HTTPBadRequest() from None
        return repondre({"ok": True})

    async def mensualites(req: web.Request) -> web.Response:
        return repondre([c.__dict__ for c in reversed(await service.base.contrats())])

    async def mensualite_ajouter(req: web.Request) -> web.Response:
        corps = await req.json()
        try:
            d = date.fromisoformat(corps["debut"])
            ct = Contrat(date(d.year, d.month, 1), float(str(corps["mensualite"]).replace(",", ".")),
                         float(str(corps.get("abonnement") or 0).replace(",", ".")))
        except (KeyError, ValueError, TypeError):
            raise web.HTTPBadRequest(text="Indiquez le premier mois, la mensualité et l'abonnement (€)") from None
        if not 0 <= ct.mensualite <= 10000 or not 0 <= ct.abonnement <= 1000:
            raise web.HTTPBadRequest(text="Montant hors limites")
        await service.base.enregistrer_contrat(ct)
        service.noter(f"Mensualité de {ct.mensualite:.2f} € à partir de {ct.debut:%m/%Y} enregistrée")
        return repondre({"ok": True})

    async def mensualite_supprimer(req: web.Request) -> web.Response:
        try:
            debut = date.fromisoformat(req.match_info["debut"])
        except ValueError:
            raise web.HTTPBadRequest() from None
        await service.base.supprimer_contrat(debut)
        return repondre({"ok": True})

    # ---------------------------------------------------------------- catalogue des offres et contrat

    async def offres_resume(req: web.Request) -> web.Response:
        return repondre(service.catalogue.resume())

    async def offres_liste(req: web.Request) -> web.Response:
        nom = req.query.get("fournisseur", "")
        return repondre(service.catalogue.offres(nom, req.query.get("type") or None, req.query.get("historique") == "1"))

    async def offres_actualiser(req: web.Request) -> web.Response:
        return repondre({"resultat": await service.actualiser_catalogue(), **service.catalogue.resume()})

    async def contrat(req: web.Request) -> web.Response:
        return repondre({"contrat": await service.base.lire_etat("contrat"),
                         "abonnements": [{"debut": d, "montant": m} for d, m in reversed(await service.base.abonnements())],
                         "puissance_compteur": service.puissance_kva})

    async def contrat_apercu(req: web.Request) -> web.Response:
        q = req.query
        try:
            h = service.catalogue.historique_contrat(q["fournisseur"], q["offre"], q["type"], int(q["puissance"]))
        except (KeyError, ValueError):
            raise web.HTTPBadRequest(text="fournisseur, offre, type et puissance attendus") from None
        return repondre(h)

    async def contrat_appliquer(req: web.Request) -> web.Response:
        c = await req.json()
        try:
            r = await service.appliquer_contrat(str(c["fournisseur"]), str(c["offre"]), str(c["type"]), int(c["puissance"]),
                                                bool(c.get("remplacer", True)))
        except (KeyError, TypeError):
            raise web.HTTPBadRequest(text="fournisseur, offre, type et puissance attendus") from None
        except ValueError as e:
            raise web.HTTPBadRequest(text=str(e)) from None
        return repondre(r)

    async def contribution_prompt(req: web.Request) -> web.Response:
        return repondre({"texte": service.catalogue.prompt(req.query.get("fournisseur", "").strip() or "?")})

    async def contribution_verifier(req: web.Request) -> web.Response:
        c = await req.json()
        return repondre(service.catalogue.verifier(str(c.get("texte", "")), c.get("fournisseur") or None, str(c.get("source", "")),
                                                   _selection(c)))

    async def contribution_appliquer(req: web.Request) -> web.Response:
        c = await req.json()
        v = service.catalogue.verifier(str(c.get("texte", "")), c.get("fournisseur") or None, selection=_selection(c))
        if not v["ok"]:
            raise web.HTTPBadRequest(text="; ".join(v["erreurs"][:5]))
        if not v["retenues"]:
            raise web.HTTPBadRequest(text="Aucune offre cochée")
        await service.appliquer_contribution_locale(v["contribution"])
        return repondre({"ok": True})

    async def contribution_oublier(req: web.Request) -> web.Response:
        await service.oublier_contributions_locales()
        return repondre({"ok": True})

    # ---------------------------------------------------------------- exports InfluxDB / VictoriaMetrics

    def _type_export(req: web.Request) -> str:
        t = req.match_info["type"]
        if t not in exp.TYPES_EXPORT:
            raise web.HTTPNotFound()
        return t

    async def exports_liste(req: web.Request) -> web.Response:
        etats = await service.etat_exports()
        configs = {t: await service.config_export(t) for t in exp.TYPES_EXPORT}
        return repondre({t: {**c.public(), "etat": etats.get(t), "probleme": service.probleme_export(c, etats.get(t))}
                         for t, c in configs.items()})

    async def export_enregistrer(req: web.Request) -> web.Response:
        t = _type_export(req)
        c = await service.enregistrer_config_export(t, await req.json())
        return repondre({**c.public(), "erreurs": c.erreurs()})

    async def export_tester(req: web.Request) -> web.Response:
        t = _type_export(req)
        c = await service.config_export(t)
        if c.erreurs():
            raise web.HTTPBadRequest(text="; ".join(c.erreurs()))
        try:
            async with aiohttp.ClientSession() as s:
                return repondre({"ok": True, "message": await exp.tester(s, c)})
        except Exception as e:  # noqa: BLE001
            return repondre({"ok": False, "message": f"Échec : {e}"})

    async def export_lancer(req: web.Request) -> web.Response:
        t = _type_export(req)
        corps = await req.json() if req.can_read_body else {}
        try:
            return repondre(await service.exporter(t, complet=bool(corps.get("complet"))))
        except ValueError as e:
            raise web.HTTPBadRequest(text=str(e)) from None

    async def export_metriques(req: web.Request) -> web.Response:
        t = _type_export(req)
        c = await service.config_export(t)
        if c.erreurs():
            return repondre({"ok": False, "message": "; ".join(c.erreurs()), "metriques": []})
        try:
            async with aiohttp.ClientSession() as s:
                noms = await exp.metriques(s, c)
            return repondre({"ok": True, "metriques": noms,
                             "message": "Liste non disponible pour InfluxDB 2.x" if t == "influxdb" and c.version == "2.x" else ""})
        except Exception as e:  # noqa: BLE001
            return repondre({"ok": False, "message": f"Échec : {e}", "metriques": []})

    async def export_jc144(req: web.Request) -> web.Response:
        """CSV de la courbe 30 min pour le comparateur de JC144 (jours complets seulement)."""
        auj = aujourd_hui()
        fin = _date(req, "fin", auj - timedelta(days=1))
        debut = _date(req, "debut", (await service.base.premier_jour()) or fin - timedelta(days=365))
        if debut > fin:
            raise web.HTTPBadRequest(text="La date de début est après la date de fin")
        d0, _ = bornes_jour(debut)
        _, d1 = bornes_jour(fin)
        res = jc144.construire(await service.base.courbe(d0, d1), service.prm or "inconnu")
        if res is None:
            raise web.HTTPNotFound(text="Aucun jour complet (48 demi-heures) sur cette période")
        nom, texte, n = res
        return web.Response(text=texte, content_type="text/csv", charset="utf-8",
                            headers={"Content-Disposition": f'attachment; filename="{nom}"', "X-Jours": str(n)})

    async def import_edf(req: web.Request) -> web.Response:
        """Archive « Télécharger mes données » de l'espace client EDF (.zip) ou ses CSV, en multipart."""
        if service.import_en_cours:
            raise web.HTTPConflict(text="Un import ou un recalcul est déjà en cours")
        fichiers: dict[str, bytes] = {}
        hc: dict[str, str] = {}  # contrat HC/HP : plages, avant, change_le
        lecteur = await req.multipart()
        async for partie in lecteur:
            if partie.filename:
                fichiers[partie.filename] = await partie.read()
            elif partie.name in ("plages", "avant", "change_le"):
                hc[partie.name] = (await partie.text()).strip()
        if not fichiers:
            raise web.HTTPBadRequest(text="Aucun fichier reçu")
        try:
            return repondre(await service.importer_edf(fichiers, hc or None))
        except ValueError as e:
            raise web.HTTPBadRequest(text=str(e)) from None
        except Exception as e:  # noqa: BLE001 (archive illisible…)
            raise web.HTTPBadRequest(text=f"Fichiers illisibles : {e}") from None

    async def import_med(req: web.Request) -> web.Response:
        """Sauvegarde ou base de MyElectricalData (.tar, cache.db ou myelectricaldata.db, en multipart), ou années copiées (texte JSON collé)."""
        if service.import_en_cours:
            raise web.HTTPConflict(text="Un import ou un recalcul est déjà en cours")
        try:
            if req.content_type == "multipart/form-data":
                # Le fichier contient aussi des jetons d'accès : copié à part le temps de la lecture, puis effacé
                with tempfile.TemporaryDirectory(prefix="med-") as dossier:
                    base = Path(dossier) / "med.db"
                    async for partie in await req.multipart():
                        if partie.filename and not base.exists():
                            with base.open("wb") as f:
                                while bloc := await partie.read_chunk(1 << 20):
                                    f.write(bloc)
                    if not base.exists():
                        raise ValueError("Aucun fichier reçu")
                    return repondre(await service.importer_med(base))
            return repondre(await service.importer_med(await req.text()))
        except ValueError as e:
            raise web.HTTPBadRequest(text=str(e)) from None

    async def import_med_retirer(req: web.Request) -> web.Response:
        if service.import_en_cours:
            raise web.HTTPConflict(text="Un import ou un recalcul est déjà en cours")
        annee = req.query.get("annee", "")
        if annee and not (annee.isascii() and annee.isdigit() and len(annee) == 4):
            raise web.HTTPBadRequest(text="Année invalide")
        await service.oublier_med(int(annee) if annee else None)
        return repondre({"ok": True})

    async def production_vue(req: web.Request) -> web.Response:
        return repondre(await service.production())

    async def production_contrat(req: web.Request) -> web.Response:
        try:
            return repondre(await service.enregistrer_contrat_rachat(await req.json()))
        except ValueError as e:
            raise web.HTTPBadRequest(text=str(e)) from None

    async def logement_lire(req: web.Request) -> web.Response:
        return repondre(await service.logement())

    async def logement_enregistrer(req: web.Request) -> web.Response:
        try:
            d = await req.json()
            if not isinstance(d, dict):
                raise ValueError("Requête invalide")
            return repondre(await service.enregistrer_logement(d))
        except ValueError as e:
            raise web.HTTPBadRequest(text=str(e)) from None

    async def appareils(req: web.Request) -> web.Response:
        fin = min(_date(req, "fin", aujourd_hui()), aujourd_hui())
        debut = _date(req, "debut", fin - timedelta(days=30))
        if not 0 <= (fin - debut).days < JOURS_MAX:
            raise web.HTTPBadRequest(text="Choisissez une période d'un an au plus, dont le début précède la fin")
        return await _lire_appareils(service.appareils(debut, fin))

    async def appareils_compteur(req: web.Request) -> web.Response:
        """Compteur du contrat, de l'année civile (?quel=annee) ou de la période libre (?quel=libre)."""
        quel = req.query.get("quel", "contrat")
        if quel not in COMPTEURS:
            raise web.HTTPBadRequest(text="Compteur inconnu")
        return await _lire_appareils(service.compteur_appareils(quel))

    async def appareils_compteur_regler(req: web.Request) -> web.Response:
        try:
            d = await req.json()
            if not isinstance(d, dict):
                raise ValueError
        except ValueError:
            raise web.HTTPBadRequest(text="Requête invalide") from None

        async def regler() -> dict:
            try:
                await service.regler_compteur_appareils(d)
            except ValueError as e:
                raise web.HTTPBadRequest(text=str(e)) from None
            return await service.compteur_appareils(d.get("quel", "contrat"))
        return await _lire_appareils(regler())

    async def appareils_journee(req: web.Request) -> web.Response:
        return await _lire_appareils(service.journee_appareil(req.query.get("id", ""), _date(req, "jour", aujourd_hui()),
                                                                 req.query.get("estime") == "1"))

    async def _lire_appareils(lecture) -> web.Response:
        if not service.cfg.page_appareils:
            lecture.close()
            raise web.HTTPNotFound(text="La page Appareils est désactivée (option page_appareils)")
        try:
            return repondre(await lecture)
        except ValueError as e:
            raise web.HTTPNotFound(text=str(e)) from None
        except (ErreurHA, TimeoutError, ConnectionError) as e:
            log.warning("Appareils : Home Assistant ne répond pas (%s)", e or type(e).__name__)
            raise web.HTTPServiceUnavailable(text="Home Assistant n'est pas joignable : cette page lit ses compteurs d'énergie.") from None

    async def import_enedis(req: web.Request) -> web.Response:
        """Fichiers journaliers du site Enedis (.xlsx ou .csv), en multipart."""
        if service.import_en_cours:
            raise web.HTTPConflict(text="Un import ou un recalcul est déjà en cours")
        fichiers: dict[str, bytes] = {}
        async for partie in await req.multipart():
            if partie.filename:
                fichiers[partie.filename] = await partie.read()
        if not fichiers:
            raise web.HTTPBadRequest(text="Aucun fichier reçu")
        try:
            return repondre(await service.importer_enedis(fichiers))
        except ValueError as e:
            raise web.HTTPBadRequest(text=str(e)) from None

    # ---------------------------------------------------------------- signaux publics

    async def signaux(req: web.Request) -> web.Response:
        if req.query.get("actualiser") == "1" and req[ADMIN]:
            await service.actualiser_signaux(force=True)
        elif not service.signaux:
            await service.actualiser_signaux()
        jour = aujourd_hui()
        conso = None
        lignes = await service.base.jours(jour, jour)
        if lignes and lignes[0].get("total_kwh") is not None:
            conso = lignes[0]["total_kwh"]
        return repondre({"sources": service.signaux, "a_venir": service.jours_a_venir(), "rouges_a_placer": service.rouges_a_placer(),
                         "conso_aujourdhui": conso,
                         "niveau_carbone": sg.niveau_carbone(((service.signaux.get("carbone") or {}).get("donnees") or {}).get("actuel")),
                         "cle_ecowatt": bool(service.cfg.rte_ecowatt_cle)})

    # ---------------------------------------------------------------- export MQTT

    async def capteurs_lire(req: web.Request) -> web.Response:
        c = await service.config_capteurs()
        # Adresse lue par Home Assistant : nom de l'add-on sur le réseau interne, sinon celle du navigateur
        url = f"http://{req.host}" if service.cfg.autonome or service.cfg.mode_demo else f"http://{socket.gethostname()}:{service.cfg.port_web}"
        return repondre({**{k: v for k, v in c.items() if k != "entites"}, "nombre": len(c["entites"]), "ha_connecte": service.ha.connecte.is_set(),
                         "yaml": cap.yaml(service.entites_ha(), url, c["prefixe"], jeton=acces.jeton)})

    async def capteurs_enregistrer(req: web.Request) -> web.Response:
        try:
            return repondre({"ok": True, "message": await service.enregistrer_capteurs(await req.json())})
        except Exception as e:  # noqa: BLE001
            return repondre({"ok": False, "message": str(e) or type(e).__name__})

    async def capteurs_valeurs(req: web.Request) -> web.Response:
        return repondre(await service.valeurs_capteurs())

    async def mqtt_lire_config(req: web.Request) -> web.Response:
        etat = await service.base.lire_etat("mqtt", {}) or {}
        return repondre({**(await service.config_mqtt()).public(), "dernier": etat.get("dernier"), "erreur": etat.get("erreur"),
                         "prm": service.prm, "doublon": service.mqtt_doublon})

    async def mqtt_enregistrer(req: web.Request) -> web.Response:
        return repondre((await service.enregistrer_config_mqtt(await req.json())).public())

    async def mqtt_tester(req: web.Request) -> web.Response:
        try:
            return repondre({"ok": True, "message": await mq.tester(await service.config_mqtt_effective(), service.prm or "")})
        except Exception as e:  # noqa: BLE001
            return repondre({"ok": False, "message": f"Échec : {e}"})

    async def mqtt_publier(req: web.Request) -> web.Response:
        try:
            return repondre({"ok": True, **await service.publier_mqtt(forcer_decouverte=True)})
        except Exception as e:  # noqa: BLE001
            return repondre({"ok": False, "message": f"Échec : {e}"})

    async def mqtt_messages(req: web.Request) -> web.Response:
        cfg = await service.config_mqtt_effective()
        try:
            msgs = await mq.lire(cfg, service.prm or "")
        except Exception as e:  # noqa: BLE001
            return repondre({"ok": False, "message": f"Lecture impossible : {e}", "messages": []})
        return repondre({"ok": True, "broker": f"{cfg.hote}:{cfg.port}", "messages": msgs})

    # ---------------------------------------------------------------- comparatif des offres

    async def comparatif(req: web.Request) -> web.Response:
        q = req.query
        try:
            debut = date.fromisoformat(q["debut"]) if q.get("debut") else None
            fin = date.fromisoformat(q["fin"]) if q.get("fin") else None
        except ValueError:
            raise web.HTTPBadRequest(text="Dates attendues au format AAAA-MM-JJ") from None
        if debut and fin and fin < debut:
            raise web.HTTPBadRequest(text="La fin doit suivre le début")
        try:
            return repondre(await service.comparer_offres(debut, fin, q.get("plages")))
        except ValueError as e:
            raise web.HTTPBadRequest(text=str(e)) from None

    # ---------------------------------------------------------------- corrections de la base

    GRANDEURS_CORRIGEABLES = ("easf01", "easf02", "easf03", "easf04", "easf05", "easf06", "east", "eait", "smaxsn", "smaxsn_1",
                              "ccasn", "ltarf", "stge", "ngtf")

    def _periode(d: dict) -> tuple[str, datetime, datetime]:
        g = str(d.get("grandeur", ""))
        if g not in GRANDEURS_CORRIGEABLES:
            raise web.HTTPBadRequest(text="Grandeur inconnue")
        try:
            debut = datetime.fromisoformat(str(d["debut"])).replace(tzinfo=PARIS)
            fin = datetime.fromisoformat(str(d["fin"])).replace(tzinfo=PARIS)
        except (KeyError, ValueError):
            raise web.HTTPBadRequest(text="Début et fin attendus (AAAA-MM-JJTHH:MM)") from None
        if fin <= debut:
            raise web.HTTPBadRequest(text="La fin doit suivre le début")
        return g, debut, fin

    async def correction_releves(req: web.Request) -> web.Response:
        g, debut, fin = _periode(dict(req.query))
        n, lignes = await service.base.releves_periode(g, debut, fin)
        return repondre({"nombre": n, "releves": lignes})

    async def correction_supprimer(req: web.Request) -> web.Response:
        d = await req.json()
        g, debut, fin = _periode(d)
        if not d.get("confirmer"):
            raise web.HTTPBadRequest(text="Confirmation attendue")
        if service.import_en_cours:
            raise web.HTTPConflict(text="Un import ou un recalcul est en cours")
        return repondre({"supprimes": await service.supprimer_releves(g, debut, fin)})

    async def correction_couleur(req: web.Request) -> web.Response:
        d = await req.json()
        try:
            jour = date.fromisoformat(str(d["jour"]))
        except (KeyError, ValueError):
            raise web.HTTPBadRequest(text="Jour attendu (AAAA-MM-JJ)") from None
        couleur = d.get("couleur") or None
        if couleur not in (None, *COULEURS):
            raise web.HTTPBadRequest(text="Couleur : BLEU, BLANC, ROUGE, ou vide pour revenir à la couleur relevée")
        await service.corriger_couleur(jour, couleur)
        return repondre({"ok": True})

    async def correction_totaux(_req: web.Request) -> web.Response:
        return repondre([{"jour": j, "kwh": k} for j, k in (await service.base.totaux_manuels()).items()])

    async def correction_total(req: web.Request) -> web.Response:
        d = await req.json()
        try:
            jour = date.fromisoformat(str(d["jour"]))
            kwh = None if d.get("kwh") is None else float(str(d["kwh"]).replace(",", "."))
        except (KeyError, ValueError):
            raise web.HTTPBadRequest(text="Jour (AAAA-MM-JJ) et total en kWh attendus") from None
        if service.import_en_cours:
            raise web.HTTPConflict(text="Un import ou un recalcul est en cours")
        try:
            await service.corriger_total(jour, kwh)
        except ValueError as e:
            raise web.HTTPBadRequest(text=str(e)) from None
        return repondre({"ok": True})

    async def correction_recalculer(req: web.Request) -> web.Response:
        d = await req.json()
        try:
            a, b = date.fromisoformat(str(d["debut"])), date.fromisoformat(str(d["fin"]))
        except (KeyError, ValueError):
            raise web.HTTPBadRequest(text="Début et fin attendus (AAAA-MM-JJ)") from None
        en_fond(service._recalculer_corrige(min(a, b), max(a, b)))
        service.noter(f"Recalcul demandé du {min(a, b):%d/%m/%Y} au {max(a, b):%d/%m/%Y}")
        return repondre({"ok": True})

    # ---------------------------------------------------------------- export, restauration, envoi externe

    async def base_exporter(req: web.Request) -> web.Response:
        try:
            contenu = await service.exporter_base()
        except Exception as e:  # noqa: BLE001
            raise web.HTTPInternalServerError(text=f"Export impossible : {e}") from None
        nom = sv.nom_fichier(datetime.now(PARIS), req.query.get("appareils") == "1")
        return web.Response(body=contenu, content_type="application/gzip",
                            headers={"Content-Disposition": f'attachment; filename="{nom}"'})

    async def base_restaurer(req: web.Request) -> web.Response:
        if service.import_en_cours:
            raise web.HTTPConflict(text="Un import ou un recalcul est en cours")
        contenu = b""
        async for partie in await req.multipart():
            if partie.filename:
                contenu = await partie.read()
        if not contenu:
            raise web.HTTPBadRequest(text="Aucun fichier reçu")
        try:
            await service.restaurer_base(contenu)
        except ValueError as e:
            raise web.HTTPBadRequest(text=str(e)) from None
        except Exception as e:  # noqa: BLE001
            raise web.HTTPBadRequest(text=f"Restauration refusée, base inchangée : {e}") from None
        return repondre({"ok": True})

    def _destination_publique(d: dict) -> dict:
        publique = {**sv.config_destination(d).public(), **{k: d.get(k) for k in ("id", "nom", "type", "dernier", "erreur")}}
        if d["type"] == "dossier":
            publique["support"] = sv.support(d["chemin"], service.racines_dossier)
        return publique

    async def destinations_lire(req: web.Request) -> web.Response:
        return repondre({"destinations": [_destination_publique(d) for d in await service.destinations()],
                         "partages": await asyncio.to_thread(sv.partages, service.racines_dossier), "autonome": service.cfg.autonome})

    async def destination_enregistrer(req: web.Request) -> web.Response:
        try:
            return repondre(_destination_publique(await service.enregistrer_destination(await req.json())))
        except ValueError as e:
            raise web.HTTPBadRequest(text=str(e)) from None

    async def destination_supprimer(req: web.Request) -> web.Response:
        await service.supprimer_destination(req.match_info["id"])
        return repondre({"ok": True})

    async def destination_tester(req: web.Request) -> web.Response:
        try:
            return repondre({"ok": True, "message": await service.tester_destination(req.match_info["id"])})
        except Exception as e:  # noqa: BLE001
            return repondre({"ok": False, "message": f"Échec : {e or type(e).__name__}"})

    async def destinations_envoyer(req: web.Request) -> web.Response:
        """Une destination (/api/sauvegardes/{id}/envoyer) ou toutes celles qui sont actives (/api/sauvegardes/envoyer)."""
        try:
            return repondre({"resultats": await service.sauvegarder(req.match_info.get("id"), req.query.get("appareils") == "1")})
        except ValueError as e:
            raise web.HTTPBadRequest(text=str(e)) from None
        except Exception as e:  # noqa: BLE001
            raise web.HTTPInternalServerError(text=f"Export impossible : {e}") from None

    async def import_edf_heures_creuses(_req: web.Request) -> web.Response:
        return repondre(await service.heures_creuses_edf())

    async def import_edf_controle(req: web.Request) -> web.Response:
        if not service.quotidien_edf:
            return repondre({"jours": 0})
        return repondre({"en_cours": service.import_en_cours, **await service.controle_edf(service.quotidien_edf)})

    async def reimporter(req: web.Request) -> web.Response:
        if service.import_en_cours:
            raise web.HTTPConflict(text="Un import est déjà en cours")
        en_fond(service.importer(complet=True))
        return repondre({"ok": True})

    app.router.add_get("/", statique)
    app.router.add_get("/api/etat", etat)
    app.router.add_get("/api/sante", sante)
    app.router.add_post("/api/connexion", acces.connexion)
    app.router.add_post("/api/deconnexion", acces.deconnexion)
    app.router.add_get("/api/acces", acces.lire)
    app.router.add_post("/api/acces", acces.enregistrer)
    app.router.add_get("/api/configuration", configuration_lire)
    app.router.add_post("/api/configuration", configuration_enregistrer)
    app.router.add_post("/api/configuration/tester-mqtt", configuration_tester_mqtt)
    app.router.add_post("/api/configuration/tester-ha", configuration_tester_ha)
    app.router.add_get("/api/notifications", notif_lire)
    app.router.add_post("/api/notifications", notif_enregistrer)
    app.router.add_post("/api/notifications/tester", notif_tester)
    app.router.add_get("/api/notifications/services", notif_services)
    app.router.add_get("/api/puissance/analyse", puissance_analyse)
    app.router.add_get("/api/reglages", reglages_lire)
    app.router.add_post("/api/reglages", reglages_enregistrer)
    app.router.add_get("/api/jours", jours)
    app.router.add_get("/api/courbe", courbe)
    app.router.add_get("/api/capteur", capteur_carte)
    app.router.add_get("/api/prix", prix)
    app.router.add_post("/api/prix", prix_ajouter)
    app.router.add_delete("/api/prix/{debut}", prix_supprimer)
    app.router.add_post("/api/import", reimporter)
    app.router.add_get("/api/mois", mois)
    app.router.add_post("/api/import/edf", import_edf)
    app.router.add_post("/api/import/enedis", import_enedis)
    app.router.add_post("/api/import/med", import_med)
    app.router.add_delete("/api/import/med", import_med_retirer)
    app.router.add_get("/api/production", production_vue)
    app.router.add_post("/api/production/contrat", production_contrat)
    app.router.add_get("/api/logement", logement_lire)
    app.router.add_post("/api/logement", logement_enregistrer)
    app.router.add_get("/api/appareils", appareils)
    app.router.add_get("/api/appareils/journee", appareils_journee)
    app.router.add_get("/api/appareils/compteur", appareils_compteur)
    app.router.add_post("/api/appareils/compteur", appareils_compteur_regler)
    app.router.add_get("/api/import/edf/controle", import_edf_controle)
    app.router.add_get("/api/import/edf/heures-creuses", import_edf_heures_creuses)
    app.router.add_get("/api/comparatif", comparatif)
    app.router.add_get("/api/signaux", signaux)
    app.router.add_get("/api/capteurs", capteurs_lire)
    app.router.add_post("/api/capteurs", capteurs_enregistrer)
    app.router.add_get("/api/capteurs/valeurs", capteurs_valeurs)
    app.router.add_get("/api/mqtt", mqtt_lire_config)
    app.router.add_post("/api/mqtt", mqtt_enregistrer)
    app.router.add_post("/api/mqtt/tester", mqtt_tester)
    app.router.add_post("/api/mqtt/publier", mqtt_publier)
    app.router.add_get("/api/mqtt/messages", mqtt_messages)
    app.router.add_get("/api/corrections/releves", correction_releves)
    app.router.add_post("/api/corrections/supprimer", correction_supprimer)
    app.router.add_get("/api/corrections/totaux", correction_totaux)
    app.router.add_post("/api/corrections/total", correction_total)
    app.router.add_post("/api/corrections/couleur", correction_couleur)
    app.router.add_post("/api/corrections/recalculer", correction_recalculer)
    app.router.add_get("/api/base/export", base_exporter)
    app.router.add_post("/api/base/restaurer", base_restaurer)
    app.router.add_get("/api/sauvegardes", destinations_lire)
    app.router.add_post("/api/sauvegardes", destination_enregistrer)
    app.router.add_post("/api/sauvegardes/envoyer", destinations_envoyer)
    app.router.add_delete("/api/sauvegardes/{id}", destination_supprimer)
    app.router.add_post("/api/sauvegardes/{id}/tester", destination_tester)
    app.router.add_post("/api/sauvegardes/{id}/envoyer", destinations_envoyer)
    app.router.add_get("/api/taxes", taux_liste)
    app.router.add_post("/api/taxes", taux_ajouter)
    app.router.add_delete("/api/taxes/{debut}", taux_supprimer)
    app.router.add_get("/api/export/jc144", export_jc144)
    app.router.add_get("/api/exports", exports_liste)
    app.router.add_post("/api/exports/{type}", export_enregistrer)
    app.router.add_post("/api/exports/{type}/tester", export_tester)
    app.router.add_post("/api/exports/{type}/exporter", export_lancer)
    app.router.add_get("/api/exports/{type}/metriques", export_metriques)
    app.router.add_get("/api/offres/resume", offres_resume)
    app.router.add_get("/api/offres", offres_liste)
    app.router.add_post("/api/offres/actualiser", offres_actualiser)
    app.router.add_get("/api/contrat", contrat)
    app.router.add_get("/api/contrat/apercu", contrat_apercu)
    app.router.add_post("/api/contrat", contrat_appliquer)
    app.router.add_get("/api/contribution/prompt", contribution_prompt)
    app.router.add_post("/api/contribution/verifier", contribution_verifier)
    app.router.add_post("/api/contribution/appliquer", contribution_appliquer)
    app.router.add_post("/api/contribution/oublier", contribution_oublier)
    app.router.add_get("/api/mensualites", mensualites)
    app.router.add_post("/api/mensualites", mensualite_ajouter)
    app.router.add_delete("/api/mensualites/{debut}", mensualite_supprimer)
    app.router.add_get("/{nom}", statique)
    return app
