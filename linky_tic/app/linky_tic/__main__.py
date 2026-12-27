"""Point d'entrée : python -m linky_tic"""

from __future__ import annotations

import asyncio
import logging
from datetime import date, timedelta

from aiohttp import web

from . import __version__
from .config import charger
from .db import Base
from .ha import ClientHA
from .masque import Formateur, Masque
from .service import Service
from .web import application

log = logging.getLogger("linky_tic")


async def principal() -> None:
    cfg = charger()
    masque = Masque()
    masque.ajouter(cfg.prm)
    sortie = logging.StreamHandler()
    sortie.setFormatter(Formateur("%(asctime)s %(levelname)s %(name)s : %(message)s", masque))
    logging.basicConfig(level=logging.DEBUG if cfg.debug else logging.INFO, handlers=[sortie])
    logging.getLogger("aiohttp.access").setLevel(logging.WARNING)
    log.info("Linky TIC %s", __version__)
    base = await Base.ouvrir(cfg.dsn)
    await masque.charger(base)
    if cfg.mode_demo:
        from . import demo

        demo.config_demo(cfg)
        ha = demo.HADemo(demo.calendrier_tempo(date.today() - timedelta(days=420), date.today() + timedelta(days=2)))
        log.warning("MODE DÉMO : données fictives dans la base linky_tic_demo, rien n'est lu ni écrit dans Home Assistant")
    else:
        ha = ClientHA(cfg.ha_ws, cfg.ha_rest, cfg.ha_jeton)
    service = Service(cfg, base, ha, masque)

    runner = web.AppRunner(application(service))
    await runner.setup()
    await web.TCPSite(runner, "0.0.0.0", cfg.port_web).start()
    log.info("Interface web sur le port %s (ingress)", cfg.port_web)
    if cfg.port_direct:
        await web.TCPSite(runner, "0.0.0.0", cfg.port_direct).start()
        log.info("Accès direct à l'interface sur le port %s (réseau local ; mot de passe facultatif dans Réglages › Accès)", cfg.port_direct)

    boucle = asyncio.create_task(service.boucle())
    catalogue = asyncio.create_task(service.boucle_catalogue())  # noqa: F841 (gardée en vie)
    versions_publiees = asyncio.create_task(service.boucle_versions())  # noqa: F841
    firmware = asyncio.create_task(service.boucle_firmware())  # noqa: F841
    couleurs_rte = asyncio.create_task(service.boucle_rte())  # noqa: F841
    signaux = asyncio.create_task(service.boucle_signaux())  # noqa: F841
    if cfg.mode_demo:
        await ha.connecter()
        await demo.preparer(service)
        await asyncio.Event().wait()
    exports = asyncio.create_task(service.boucle_exports())  # noqa: F841
    sauvegardes = asyncio.create_task(service.boucle_sauvegarde())  # noqa: F841
    mqtt = asyncio.create_task(service.boucle_mqtt())  # noqa: F841
    capteurs = asyncio.create_task(service.boucle_capteurs())  # noqa: F841
    notifications = asyncio.create_task(service.boucle_notifications())  # noqa: F841
    if not cfg.configure:
        log.warning("Linky TIC n'est pas encore configuré : ouvrez l'interface (port %s) pour choisir la source "
                    "du ZLinky (Zigbee2MQTT ou Home Assistant)", cfg.port_web)
        service.noter("En attente de configuration : choisissez la source du ZLinky dans la page Configuration", "warning")
        await asyncio.Event().wait()
    if cfg.source == "mqtt":
        # ZLinky lu dans Zigbee2MQTT ; Home Assistant (facultatif) ne sert qu'aux publications et notifications
        zlinky = asyncio.create_task(service.demarrer_source_mqtt())  # noqa: F841
        if not cfg.ha_jeton:
            log.info("Source Zigbee2MQTT sans Home Assistant : capteur, statistiques et notifications désactivés "
                     "(l'export MQTT avec découverte fournit les entités)")
            await asyncio.Event().wait()
    attente = 5
    while True:
        try:
            await ha.connecter()
            attente = 5
            if cfg.source == "mqtt":
                service.noter("Connecté à Home Assistant (publications et notifications ; le ZLinky est lu dans Zigbee2MQTT)")
            else:
                await service.demarrer()
            # Attendre la perte de connexion
            while ha.connecte.is_set():
                await asyncio.sleep(5)
            service.noter("Connexion à Home Assistant perdue, reconnexion…", "warning")
        except Exception as e:  # noqa: BLE001
            service.noter(f"Home Assistant injoignable : {e}", "warning")
            log.debug("connexion", exc_info=True)
        await ha.fermer()
        await asyncio.sleep(attente)
        attente = min(attente * 2, 300)
    boucle.cancel()  # pragma: no cover


def main() -> None:
    asyncio.run(principal())


if __name__ == "__main__":
    main()
