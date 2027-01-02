<p align="center">
  🇫🇷 <a href="README.md">Français</a> · 🇬🇧 <a href="README.en.md">English</a> · 🇩🇪 <strong>Deutsch</strong> · 🇪🇸 <a href="README.es.md">Español</a> · 🇷🇺 <a href="README.ru.md">Русский</a> · 🇸🇦 <a href="README.ar.md">العربية</a>
</p>

<p>
  ☕ <strong>Wenn dir dieses Add-on nützt, kannst du das Projekt unterstützen:</strong>
</p>

<div style="white-space: nowrap; line-height: 0;">
  <a
    href="https://www.buymeacoffee.com/Marlboro62"
    target="_blank"
    rel="noopener noreferrer"
    style="display: inline-block; text-decoration: none; vertical-align: middle;"
  ><img
    src="https://img.buymeacoffee.com/button-api/?text=Buy%20me%20a%20coffee&emoji=%E2%98%95&slug=Marlboro62&button_colour=FF5F5F&font_colour=ffffff&font_family=Cookie&outline_colour=000000&coffee_colour=FFDD00"
    alt="Buy me a coffee"
    height="45"
    style="display: block; border: 0;"
  ></a>&nbsp;&nbsp;<a
    href="https://ko-fi.com/M4M2QL45X"
    target="_blank"
    rel="noopener noreferrer"
    style="display: inline-block; text-decoration: none; vertical-align: middle;"
  ><img
    src="https://storage.ko-fi.com/cdn/kofi6.png?v=6"
    alt="Das Projekt auf Ko-fi unterstützen"
    height="45"
    style="display: block; border: 0;"
  ></a>
</div>

<p align="center"><img src="linky_tic/logo.png" alt="Linky TIC" width="250"></p>

# Linky TIC

[![Version](https://img.shields.io/github/v/release/Marlboro62/linky-tic-addon?label=version&color=41BDF5)](linky_tic/CHANGELOG.de.md)
[![Lizenz](https://img.shields.io/badge/Lizenz-private%20Nutzung-lightgrey.svg)](LICENSE)
[![CI](https://img.shields.io/github/actions/workflow/status/Marlboro62/linky-tic-addon/build.yml?branch=main&label=CI)](https://github.com/Marlboro62/linky-tic-addon/actions/workflows/build.yml)
[![Home Assistant OS](https://img.shields.io/badge/Home%20Assistant-add--on-41BDF5.svg)](https://www.home-assistant.io/addons/)
![Architekturen](https://img.shields.io/badge/arch-amd64%20%7C%20aarch64-blue.svg)
[![Commit-Aktivität](https://img.shields.io/github/commit-activity/y/Marlboro62/linky-tic-addon)](https://github.com/Marlboro62/linky-tic-addon/commits/main)
[![Online-Demo](https://img.shields.io/badge/Demo-online-4ade80.svg)](https://marlboro62.github.io/linky-tic-addon/demo/)

Home-Assistant-Add-on, das **deinen Tempo-Stromverbrauch allein über die TIC-Schnittstelle des Linky-Zählers** erfasst, ausgelesen von einem **LiXee ZLinky**. Es liefert den Tagesverbrauch, Neben- und Hauptzeit je Farbe, Kosten, Höchstleistung, die Halbstunden-Lastkurve, die Verfolgung der Abschlagszahlungen und eine geschätzte Rechnungsaufschlüsselung.

> **Zu dieser Übersetzung.** Linky ist der intelligente Zähler des französischen Netzbetreibers Enedis, und das Add-on richtet sich an französische Stromtarife (EDF Tempo, EJP, Nebenzeiten…). **Die Oberfläche des Add-ons ist auf Französisch.** Reiter- und Schaltflächennamen stehen unten fett auf Französisch, damit du sie auf dem Bildschirm wiederfindest.

[![Repository zu Home Assistant hinzufügen](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FMarlboro62%2Flinky-tic-addon)

---

## Überblick

### 🌐 [Online-Demo ausprobieren](https://marlboro62.github.io/linky-tic-addon/demo/)

Die vollständige Oberfläche im Browser, ohne Installation: ein Jahr **fiktiver Daten** (PRM `00000000000000`), alle Reiter, zum Zeitpunkt der Aufnahme eingefroren. Aktionen (Speichern, Importieren, Veröffentlichen…) sind deaktiviert.

Bildschirmfotos des **Demo-Modus** (fiktive Daten, PRM `00000000000000`). Dieselbe Demo lässt sich im Add-on oder auf einem PC starten, siehe [Demo-Modus](#demo-modus).

| Dashboard | Verbrauch |
|---|---|
| ![Dashboard](docs/captures/accueil.png) | ![Verbrauch](docs/captures/conso.png) |
| **Monatsansicht und Abschlag** | **Tarifvergleich** |
| ![Monat](docs/captures/mois.png) | ![Vergleich](docs/captures/comparatif.png) |
| **Netz: Tempo, EJP, PP, EcoWatt, CO₂** | **Vertragsleistung** |
| ![Netz](docs/captures/reseau.png) | ![Leistung](docs/captures/puissance.png) |
| **30-Minuten-Kurve** | **Importe, Korrekturen, Sicherungen** |
| ![30-Minuten-Kurve](docs/captures/courbe.png) | ![Importe, Korrekturen, Sicherungen](docs/captures/etat.png) |
| **Tage** | **Solarproduktion und Einspeisevergütung** |
| ![Tage](docs/captures/jours.png) | ![Solarproduktion und Einspeisevergütung](docs/captures/production.png) |
| **Vertrag und Preistabellen** | **Tarifkatalog** |
| ![Vertrag und Preistabellen](docs/captures/prix.png) | ![Tarifkatalog](docs/captures/offres.png) |
| **Exporte: InfluxDB, VictoriaMetrics, MQTT** | **Verbrauch je Gerät** |
| ![Exporte: InfluxDB, VictoriaMetrics, MQTT](docs/captures/exports.png) | ![Verbrauch je Gerät](docs/captures/appareils.png) |
| **Geschätztes Energielabel** | |
| ![Geschätztes Energielabel](docs/captures/etiquette.png) | |

---

## Warum Linky TIC

| | Linky TIC | Online-Dienst (Enedis-API) |
|---|---|---|
| Quelle | Der Zähler selbst, über die TIC | Enedis-Daten, einen Tag später |
| Verzögerung | Echtzeit | Am nächsten Tag |
| Konto, Einwilligung, Kontingent | Keine | Konto, Enedis-Einwilligung, Kontingente |
| Neben-/Hauptzeit je Farbe | Echte Zählwerke des Zählers (EASF01 bis 06) | Oft aus der Kurve simuliert |
| Tempo-Farbe | STGE-Register des Zählers, sonst RTE-Open-Data | Drittanbieter |
| Verlauf | Lokale PostgreSQL-Datenbank, nie bereinigt | Je nach Dienst |
| Abhängigkeiten | Keine weitere Integration | Gateway, Konto, Token |

Kurz gesagt:
- **Alles bleibt bei dir**: Messwerte und Berechnungen liegen in einer eingebetteten PostgreSQL-Datenbank, die Teil der Home-Assistant-Sicherungen ist.
- **Auf die kWh genau**: Über ein Jahr EDF-Tempo-Rechnungen beträgt die Abweichung 2 kWh von 4.067 kWh und 1,68 € von 861 € inkl. MwSt.
- **Vollständiger Verlauf**: Das EDF-Archiv „Télécharger mes données“ deckt die Tage vor dem ZLinky ab, bis zu 3 Jahre zurück.
- **Kompatibel**: Der veröffentlichte Sensor folgt dem Format der Karte [content-card-linky-new](https://github.com/Marlboro62/content-card-linky-new), und das Add-on speist das Energie-Dashboard von Home Assistant.

---

## Funktionen

### Oberfläche (Panel „Linky TIC“ in der Seitenleiste)

| Reiter | Inhalt |
|---|---|
| **Accueil** (Dashboard) | Gestern, Woche, Monat und Jahr, gestrige Höchstleistung und die letzten 30 Tage je Farbe und Tarif |
| **Consommation › Années, Mois** (Verbrauch) | Summen **je Kalenderjahr** und darunter **je Vertragszeitraum** (jedes Jahr ab dem Vertragsdatum, z. B. 13.10.), in kWh oder €, mit: Veränderung zum Vorjahr, Aufteilung Neben-/Hauptzeit und nach Farbe, Monatsvergleiche, Neben-/Hauptzeit über 12 Monate und Leistungsspitzen |
| **Consommation › Jours** (Tage) | Tagesdetails je Farbe und Tarif, als CSV exportierbar |
| **Consommation › Courbe 30 min** (30-Min-Kurve) | Lastkurve des Linky (CCASN), mit Export für den **Tarifvergleicher von JC144** |
| **Consommation › Appareils** (Geräte) | kWh und Kosten **jedes Geräts** aus dem Energie-Dashboard von Home Assistant, je Vertrag, je Kalenderjahr oder für einen freien Zeitraum, mit Neben-/Hauptzeit und Tempo-Farbe. Optional: Option `page_appareils` |
| **☀️ Production** (Erzeugung) | Mit Solaranlage: **Eigenverbrauch** (Erzeugung, Einspeisung, Quote, Ersparnis); Erzeugung pro Tag, Monat und **Vertragsjahr** sowie **Einnahmen aus der EDF-OA-Vergütung** nach deinen datierten Tarifen |
| **Budget › Bilan mensuel** (Monatlich) | Jeder Monat im Vergleich zum **gezahlten Abschlag** (Status Ersparnis, Normal oder Überschreitung, laufender Saldo, geschätzte Nachzahlung) und **geschätzte Rechnungsaufschlüsselung** (Energie netto, Stromsteuer, Grundpreis, MwSt.) |
| **Budget › Mon offre** (Vertrag) | Auswahl von Anbieter, Tarif und Leistung aus dem Katalog, mit der gesamten Preis- und Grundpreishistorie, oder manuelle Eingabe der Rechnungspreise (brutto oder netto) |
| **Budget › Comparer** (Vergleich) | Dein tatsächlicher Verbrauch zum aktuellen Preis **jedes Katalogtarifs** (Base, Neben-/Hauptzeit, Tempo, EJP, Wochenende, saisonal, Flex), Grundpreis inklusive, vom günstigsten zum teuersten sortiert. **Dein Tarif wird in der Rangliste eingeordnet**, mit der Differenz über den Zeitraum und **pro Abschlag** |
| **Budget › Catalogue** (Tarife) | Gemeinsamer Tarifkatalog und **KI-Modus**, um neue vorzuschlagen |
| **Tempo et réseau** (Netz) | **Tempo** (heute, morgen, verbleibende Tage der Saison), **EJP** (EDF-Kalender, ausgelöste und verbleibende Tage), **PP-Tage** (RTE-Spitzenzeiten), stündliches **EcoWatt**, **CO₂-Intensität** des Netzes (éCO2mix, fossiler Anteil, 24-h-Minimum und -Maximum, CO₂ des Haushalts) und **Status der Enedis-Dienste** |
| **Logement › Étiquette énergie** (Energielabel) | Geschätzte Note von A bis G aus deinem tatsächlichen Verbrauch, der Wohnfläche, der Heizung (Strom, Holz, Gas, Öl…) und dem Warmwasser. **Kein offizieller DPE** |
| **Logement › Puissance** (Höchstleistung) | Höchstleistung jedes Tages mit Uhrzeit, im Vergleich zur Vertragsleistung |
| **Réglages › Exports** | Senden an **InfluxDB** (1.8 und 2.x), **VictoriaMetrics** und einen **MQTT-Broker** (alle Daten als JSON), mit Betrachter für veröffentlichte Nachrichten |
| **Réglages › Compteur, Données et sauvegardes** (Status) | Zähler, Datenbank, **Import des EDF- oder Enedis-Verlaufs**, **Korrekturen** der Datenbank, **Export, Wiederherstellung und automatischer Upload** der Datenbank, veröffentlichter Sensor, Protokoll |
| **Réglages › Aide et contact** | Ein Problem melden, eine Idee vorschlagen, den Autor kontaktieren oder das Projekt unterstützen |

Die Kopfzeile zeigt die Farbe von heute und morgen, einen bereits angekündigten roten Tag, den TIC-Status, den aktuellen Tarif und die Auslastung der Vertragsleistung. Die Seiten sind in Menüs gruppiert, wahlweise **oben oder links**. Ein Knopf oben rechts stellt das Design ein: automatisch (folgt Home Assistant), dunkel oder hell.

### In Home Assistant

- **Sensor** `sensor.tic_linky_<PRM>_consumption` im Format der Karte `content-card-linky-new`: Tagesverbrauch, Neben-/Hauptzeit, Kosten, Höchstleistung, 30-Min-Kurve und Tempo-Farben.
- **Benachrichtigungen** (Reiter **Réglages › Alertes**): morgen roter oder weißer Tempo-Tag, morgen PP- oder EJP-Tag, EcoWatt orange oder rot, Abschlag überschritten, Leistung nahe am Limit (Tagesmaximum über einer einstellbaren Schwelle), stummer ZLinky. Jede Warnung wird nur einmal gesendet, als dauerhafte Benachrichtigung oder an die Mobil-App (`notify.mobile_app_…`).
- **Ende der Tempo-Saison** (Reiter **Tempo et réseau**): Anteil der kommenden Werktage, die bis zum 31. März rot sein werden (und der möglichen weißen Tage), anhand der verbleibenden Tage.
- **Vertragsleistung** (Reiter **Logement › Puissance**): Jahresmaximum, Tage über 90 % und 100 %, Empfehlung (beibehalten, eine Stufe senken oder erhöhen) und jährliche Grundpreisdifferenz deines Tarifs.
- **Energie-Dashboard**: externe Statistiken `linky_tic:conso_<farbe>_<hc|hp>` (kWh) und `linky_tic:cout_<farbe>_<hc|hp>` (€). Sie ergeben sechs Verbrauchsquellen, jeweils mit Kosten.

---

## Demo-Modus

Um Linky TIC ohne ZLinky auszuprobieren oder vorzuführen, mit **einem Jahr fiktiver Daten**: ein glaubwürdiger Tempo-Kalender (22 rote, 43 weiße Tage), ein elektrisch beheizter Haushalt mit 9 kVA, der EDF-Tempo-Tarif aus dem Katalog und Abschläge. Ein Banner erinnert daran, dass alles fiktiv ist, mit PRM `00000000000000`.

- **Online**: [marlboro62.github.io/linky-tic-addon/demo](https://marlboro62.github.io/linky-tic-addon/demo/), ohne Installation (eingefrorener Schnappschuss, Aktionen deaktiviert).
- **Im Add-on**: Option `mode_demo` aktivieren und neu starten. Die Daten landen in einer separaten Datenbank (`linky_tic_demo`): deine echte Datenbank bleibt unberührt, und in Home Assistant wird nichts gelesen oder geschrieben. Option deaktivieren, um zu deinen Daten zurückzukehren.
- **Auf einem PC** (Python 3.12), aus dem Repository:
  ```powershell
  cd linky_tic\app
  py -3.12 -m venv ..\..\.venv
  ..\..\.venv\Scripts\python -m pip install -e ".[dev]"
  ..\..\.venv\Scripts\python -m linky_tic.demo
  ```
  Dann http://localhost:8099 öffnen. Ein portables PostgreSQL (`pgserver`) startet in einem temporären Ordner, der beim Beenden (Strg+C) gelöscht wird. Das Erzeugen des Datenjahres dauert weniger als eine Minute. Eigenes PostgreSQL: `LINKY_TIC_DEMO_DSN=postgresql://…`. Anderer Port: `PORT_WEB`. Fiktive Solaranlage (Reiter Produktion): `LINKY_TIC_DEMO_SOLAIRE=1`.

---

## Voraussetzungen

- Ein Linky im **TIC-Standardmodus** und ein **LiXee ZLinky**, gekoppelt in **Zigbee2MQTT** oder **ZHA**.
- Die ZLinky-Entitäten in Home Assistant **aktiviert** (einige sind standardmäßig deaktiviert):

  | TIC-Wert | Rolle | Standard-Entität (Zigbee2MQTT, Gerät namens `lixee`) |
  |---|---|---|
  | EASF01 bis EASF06 | Zählwerke Blau NT, Blau HT, Weiß NT, Weiß HT, Rot NT, Rot HT | `sensor.lixee_easf01` … `sensor.lixee_easf06` |
  | EAST | Gesamtzählwerk | `sensor.lixee_east` |
  | LTARF, NGTF | Aktueller Tarif, Kalendername | `sensor.lixee_current_price`, `sensor.lixee_current_tarif` |
  | STGE | Statusregister (Farbe heute und morgen) | `sensor.lixee_status_register` |
  | SMAXSN, SMAXSN-1 | Höchstleistung heute und gestern | `sensor.lixee_smaxsn`, `sensor.lixee_smaxsn_1` |
  | SINSTS, CCASN | Momentanleistung, Lastkurve | `sensor.lixee_sinsts`, `sensor.lixee_ccasn` |
  | PREF, PRM | Vertragsleistung, PRM-Nummer | `sensor.lixee_pref`, `sensor.lixee_site_id` |

  Unter ZHA oder bei anderem Gerätenamen die Entitäten in den Optionen angeben.
- Der **Recorder** von Home Assistant, standardmäßig aktiv: der bereits aufgezeichnete Verlauf wird beim ersten Start importiert.

---

## Installation

1. Repository mit einem Klick zu Home Assistant hinzufügen:

   [![Repository zu Home Assistant hinzufügen](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FMarlboro62%2Flinky-tic-addon)

   oder von Hand: **Einstellungen › Add-ons › Add-on Store › ⋮ › Repositories**, dann hinzufügen:
   ```
   https://github.com/Marlboro62/linky-tic-addon
   ```
2. **Linky TIC** installieren. Home Assistant lädt das fertige Image von ghcr.io herunter, ohne etwas zu bauen (Home Assistant OS oder Supervised, auf amd64 oder aarch64).
3. Optionen prüfen (siehe unten), dann das Add-on starten und **In der Seitenleiste anzeigen** aktivieren.

**Updates**: **Add-on Store › ⋮ › Nach Updates suchen**, dann die neue Version installieren.

**Betas ausprobieren** (optional): das Repository `https://github.com/Marlboro62/linky-tic-addon#beta` im Store hinzufügen. „Linky TIC (bêta)“ wird **neben** der stabilen Version installiert, mit eigener Datenbank und eigenen Einstellungen. Um nichts doppelt zu schreiben, veröffentlicht sie weder den Kartensensor noch die Energie-Statistiken, außer Sie aktivieren diese Optionen.

**Zigbee2MQTT auf einem anderen Server**: Mit der Option `source: mqtt` liest Linky TIC den ZLinky **direkt aus dem Zigbee2MQTT-Topic** (standardmäßig `zigbee2mqtt/Lixee`), mit Broker und Zugangsdaten aus den Optionen `zlinky_mqtt_*`. Home Assistant wird weiterhin für Sensor, Energie-Statistiken und Benachrichtigungen genutzt.

**Proxmox (LXC)**: Linky TIC mit einem Befehl und ohne Rückfragen in einem Container installieren, mit [linky-tic-proxmox](https://github.com/Marlboro62/linky-tic-proxmox/blob/main/README.de.md). Beim ersten Öffnen der Oberfläche fragt der Reiter **Configuration**, wo der ZLinky gelesen wird (Zigbee2MQTT oder Home Assistant); Home Assistant ist dort optional.

**Synology (DSM)**: Linky TIC lässt sich als Paket auf einem Synology-NAS installieren. Die passende `.spk`-Datei von der [Seite der Version 3.0.2](https://github.com/Marlboro62/linky-tic-addon/releases/tag/v3.0.2) herunterladen:

| Ihr NAS | DSM | Datei | Vorher installieren |
|---|---|---|---|
| 64-Bit-Prozessor von Intel oder AMD | 7.0 und 7.1 | `…_dsm7.0-7.1_x86_64.spk` | **Docker** (Paket-Zentrum) |
| 64-Bit-ARM-Prozessor von Realtek oder Marvell, ohne Docker | ab 7.2 | `…_sans-docker_dsm7.2+_arm64.spk` | **Python 3.12** aus der Quelle [SynoCommunity](https://packages.synocommunity.com/) |
| 64-Bit-Prozessor von Intel oder AMD | ab 7.2 | Kein Paket: die `docker-compose.yml` unten in **Container Manager › Projekt** verwenden (nicht getestet) | **Container Manager** |

- Im **Paket-Zentrum** auf **Manuelle Installation** klicken und die Datei auswählen. DSM warnt, dass das Paket nicht von Synology stammt: Das ist normal.
- Linky TIC über das DSM-Menü oder unter `http://NAS_ADRESSE:8099` öffnen: Der Reiter **Configuration** fragt, wo der ZLinky gelesen wird. Home Assistant ist dort optional.
- Update: die neue `.spk`-Datei auf dieselbe Weise installieren; Daten und Einstellungen bleiben erhalten. Vor dem Deinstallieren die Datenbank herunterladen (**Réglages › Données et sauvegardes › Sauvegarder la base**).
- Ohne Docker ist das Senden von Sicherungen an eine **NFS**-Freigabe nicht verfügbar.
- Ausprobiert mit DSM 7.1.1 (mit Docker) und DSM 7.4 (ohne Docker).

**Docker (Home Assistant Container)**: Ohne Supervisor kann Home Assistant keine Add-ons installieren. Linky TIC in einem eigenen Container starten, mit dieser `docker-compose.yml`:

```yaml
services:
  linky-tic:
    image: ghcr.io/marlboro62/amd64-linky-tic:3.0.3  # Raspberry Pi 64 Bit: aarch64-linky-tic
    container_name: linky-tic
    restart: unless-stopped  # erforderlich: Linky TIC startet nach geänderten Einstellungen neu
    ports:
      - "8099:8099"
    volumes:
      - ./linky-tic:/data
```

- `docker compose up -d` ausführen, dann `http://ADRESSE:8099` öffnen: Der Reiter **Configuration** fragt, wo der ZLinky gelesen wird. Für Home Assistant dessen Adresse und ein langlebiges Zugriffstoken angeben (im eigenen Profil zu erstellen).
- Die übrigen Optionen der Tabelle unten stehen in `linky-tic/options.json`, zum Beispiel `{"entite_easf01": "sensor.mein_index"}`, wenn Ihre Entitäten anders heißen; danach `docker compose restart` ausführen.
- Update: die Nummer der [neuesten stabilen Version](https://github.com/Marlboro62/linky-tic-addon/releases/latest) in `image` eintragen, dann erneut `docker compose up -d` ausführen. Das Tag `latest` zeigt immer auf die neueste stabile Version.
- Die Oberfläche öffnet sich ohne Passwort, bis Sie unter **Réglages › Accès** eines festlegen. Port 8099 in jedem Fall nur im lokalen Netzwerk verwenden.

---

## Konfiguration (Reiter „Konfiguration“ des Add-ons)

| Option | Standard | Rolle |
|---|---|---|
| `entite_*` | `sensor.lixee_…` | ZLinky-Entitäten (siehe Voraussetzungen). `entite_eait` (Erzeugung) ist optional. |
| `entite_production` | leer | Energiezähler (kWh) deiner Solaranlage in Home Assistant. Leer: die Solarmodule des Energie-Dashboards. |
| `nom_capteur` | leer | Name des veröffentlichten Sensors. Wenn leer: `sensor.tic_linky_<PRM>_consumption`. `linky_<PRM>_` im Namen behalten, damit die Karte die PRM anzeigt. |
| `nb_jours` | 31 | Anzahl der Tage in den Sensorattributen (7 bis 365). |
| `prm` | leer | 14-stellige PRM, falls die TIC sie nicht liefert (Eco-Devices…). Ersetzt die aus `entite_prm`. |
| `puissance_souscrite_kva` | leer | Ersetzt die aus PREF gelesene Leistung. |
| `publier_capteur` | ja | Veröffentlicht den Sensor im Kartenformat. |
| `publier_statistiques` | ja | Veröffentlicht die Statistiken für das Energie-Dashboard. |
| `url_catalogue` | öffentliches Repository | Gemeinsamer Tarifkatalog, einmal täglich geladen. Leer: nur der mitgelieferte Katalog. |
| `rte_tempo` | ja | Liest die Farbe von morgen aus den öffentlichen Open Data von RTE (ohne Konto). |
| `signaux` | ja | Reiter **Tempo et réseau**: Tempo, EJP, EcoWatt, CO₂-Intensität und Enedis-Status, direkt an der Quelle ohne Konto gelesen. |
| `rte_ecowatt_cle` | leer | Schlüssel der RTE-API „Ecowatt“ (kostenlos), optional: ohne ihn kommt die Prognose von monecowatt.fr. |
| `grafana_password` | leer | Aktiviert einen schreibgeschützten PostgreSQL-Zugang für Grafana. |
| `admin_password` | leer | Aktiviert einen PostgreSQL-Zugang mit **Lese- und Schreibrechten** (`linky_admin`) für pgAdmin oder DBeaver. |
| `option_tarifaire` | `auto` | Zähleroption: `auto` (aus NGTF gelesen) oder erzwungen: `TEMPO`, `HC` (Nebenzeiten), `BASE`. Bestimmt gelesene Zählwerke, Preisraster, anwendbare Tarife und Entitätsnamen. |
| `source` | `ha` | Quelle der ZLinky-Werte: `ha` (Home-Assistant-Entitäten) oder `mqtt` (direkt aus Zigbee2MQTT). |
| `zlinky_mqtt_*` | leer, 1883, `zigbee2mqtt/Lixee` | Quelle `mqtt`: Zigbee2MQTT-Broker (`zlinky_mqtt_hote`, `_port`, `_utilisateur`, `_mot_de_passe`, `_tls`) und ZLinky-Topic (`zlinky_mqtt_topic`). |
| `mode_demo` | nein | Lässt das Add-on mit einem Jahr **fiktiver Daten** in einer separaten Datenbank laufen. |
| `debug` | nein | Ausführliches Protokoll. |

**Abschnitt Netzwerk** (optional):
- **8100**: direkter Zugriff auf die Oberfläche, an Home Assistant vorbei mit vollem Zugriff auch für Nicht-Administratoren. Ein **optionales Passwort** lässt sich unter **Réglages › Accès** festlegen. Nur in einem vertrauenswürdigen lokalen Netz öffnen.
- **5432**: PostgreSQL für Grafana (`grafana_password`, nur lesen) oder pgAdmin und DBeaver (`admin_password`, lesen und schreiben).

---

## Erste Schritte

1. **Add-on starten.** Es importiert den Verlauf von Home Assistant und folgt dann dem Zähler in Echtzeit. Der Reiter **Réglages › Compteur** zeigt den Fortschritt.
2. **Tarif wählen** unter **Contrat › Mon offre** (zum Beispiel EDF · Tempo · 6 kVA). Das Add-on wendet Preise und Grundpreise jedes Zeitraums an und berechnet alle Kosten neu.
3. **EDF-Verlauf importieren** (optional, aber empfohlen): Im EDF-Kundenbereich liefert „Télécharger mes données“ ein Archiv `mes-donnees-elec-….zip`. Es unverändert in **Réglages › Données et sauvegardes › Importer l'historique EDF** ablegen.
4. **Abschläge eintragen** unter **Par mois › Mensualité et abonnement**. Jede Zeile gilt ab ihrem Monat; der Abrechnungsmonat wird mit 0 € eingetragen.
5. **Karte hinzufügen** zu einem Dashboard:
   ```yaml
   type: custom:content-card-linky-new
   entity: sensor.tic_linky_<PRM>_consumption
   ```
6. **Energie-Dashboard**: unter **Einstellungen › Dashboards › Energie › Verbrauch hinzufügen** die sechs Statistiken `linky_tic:conso_…` hinzufügen, jeweils mit ihren Kosten `linky_tic:cout_…`.

### Welche Karte wählen?

Mit Linky TIC beginnen Sie am besten mit der **Carte Enedis Linky New**: Sie reicht meistens aus. Die anderen sind optional.

| Ihr Bedarf | Karte | Verwendete Daten |
|---|---|---|
| Verlauf, Kosten, Neben-/Hauptzeit, Tempo und Höchstleistung | [Carte Enedis Linky New](https://github.com/Marlboro62/content-card-linky-new) | **Linky TIC** oder MyElectricalData new |
| Der laufende Tag live und die Solarvergütung | [Cartes Linky TIC](https://github.com/Marlboro62/linky-tic-cards) | **Linky TIC** mit MQTT-Export |
| Einen ZLinky **ohne** das Add-on Linky TIC verfolgen | [Carte ZLinky](https://github.com/Marlboro62/ZLinky-Card) | ZLinky, direkt in Home Assistant |
| Die klassische Linky-Karte von MyElectricalData behalten | [Carte Enedis Linky V2](https://github.com/Marlboro62/content-card-linky-v2) | MyElectricalData V1 oder V2 |
| Leistung, Rechnung, Preise, EcoWatt… je eine Karte | [Cartes Linky Énergie](https://github.com/Marlboro62/linky-energie-cards) | Sensoren von Home Assistant |
| Sehen, was jedes Gerät kostet | [Carte Linky Appareils](https://github.com/Marlboro62/linky-appareils-card) | Smarte Steckdosen und Zähler |
| Solarmodule Tag für Tag verfolgen | [Carte Linky Solaire](https://github.com/Marlboro62/linky-solaire-card) | Sensoren für Erzeugung, Bezug und Einspeisung |

---

## Preise, Rechnungen und Steuern

### Tarifkatalog

Die Tarife stammen aus dem öffentlichen Repository [linky-tic-offres](https://github.com/Marlboro62/linky-tic-offres), das von den Nutzern gepflegt wird. Es umfasst etwa fünfzehn Anbieter und über 200 datierte Preisraster in 9 Tariftypen: BASE, HC_HP, TEMPO, EJP, SEASONAL, BASE_WEEKEND, HC_WEEKEND, HC_NUIT_WEEKEND und FLEX.

**Tarif mit dem KI-Modus vorschlagen** (Reiter **Offres**):
1. Anbieter wählen, auf **Mode IA** klicken und den Prompt in deine KI kopieren (ChatGPT, Claude, Manus…). Der Prompt enthält bereits die bekannten Tarife, damit nur Neuheiten abgefragt werden.
2. Antwort einfügen und auf **Vérifier** klicken. Das Add-on prüft Format, Plausibilität der Preise und Abweichungen zum Katalog.
3. **Appliquer chez moi** verwendet sie sofort, nur bei dir. **Proposer au catalogue commun** öffnet ein vorausgefülltes Issue auf GitHub. Nach Prüfung erhalten alle die Preisraster.

### Preise deiner Rechnungen

Unter **Contrat › Saisie manuelle d'une grille** hat jedes Preisraster ein Startdatum und gilt bis zum nächsten. Es enthält die sechs kWh-Preise, den Grundpreis oder beides.
- **Bruttopreise**: wie im Preisblatt des Anbieters.
- **Nettopreise wie auf der Rechnung**: die gedruckten Nettopreise übernehmen (zum Beispiel „Évolution au 01/02/26 : … à 0,0796 €/kWh“). Das Add-on schlägt die an diesem Datum geltende Stromsteuer und MwSt. sowie die CTA auf den Grundpreis auf.

Für mehrere Rechnungen lassen sich die Preisraster auch auf einmal im Katalogformat einfügen, über **Offres › Mode IA › Appliquer chez moi**, danach den Tarif unter **Contrat** erneut anwenden.

### Tarifvergleich

Der Reiter **Comparatif** nimmt deinen tatsächlichen Verbrauch der letzten 12 Monate (oder des gewählten Zeitraums), Halbstunde für Halbstunde. Er bewertet ihn zum **aktuellen Preis** jedes Katalogtarifs, mit dem Grundpreis deiner Leistung, und sortiert die Tarife vom günstigsten zum teuersten:
- **dein Tarif** (der unter **Contrat** angewendete oder dein eingegebenes Raster) ist an seinem Rang hervorgehoben;
- für jeden Tarif wird die **Differenz** zu deinem über den Zeitraum und **pro Abschlag** angegeben, und das Dashboard schlägt den Abschlag vor, den du mit dem günstigsten hättest;
- die Typ-Schaltflächen (Base, HC/HP, Tempo…) filtern die Tabelle.

Die **Nebenzeiten der HC/HP-Tarife** sind die deines Anschlusspunkts. Sie werden **an deinem Zähler gelesen**: Das Verteilnetz-Zählwerk im STGE-Register schaltet zu den von Enedis festgelegten Nebenzeiten um, unabhängig von deinem Tarif (letzte 30 Tage). Du kannst sie auch eingeben, etwa `22:00-06:00` oder `01:30-07:30, 12:30-14:30`. Für EJP-Tarife verwendet der Vergleich die **echten EJP-Tage** aus dem EDF-Kalender (letzte 12 Monate). Flex-Spartage und saisonale Spitzentage, für die Vergangenheit unbekannt, werden den roten Tempo-Tagen gleichgesetzt: diese Tarife sind mit **≈** markiert.

### Rechnungsaufschlüsselung

**Par mois** zeigt die geschätzte Rechnungsaufschlüsselung für den gewählten Zeitraum: Energie netto, Stromsteuer, Grundpreis netto (inkl. CTA) und MwSt. Die Steuersätze sind seit 2022 datiert, einschließlich 5,5 % MwSt. auf den Grundpreis bis 31.07.2025. Sie lassen sich auf derselben Seite ändern. Der Grundpreis wird tagesanteilig berechnet, wenn er sich im Monat ändert.

---

## Tempo-Farben

Die **Farbe des Tages** ist die des Tempo-Tages, von 6 bis 6 Uhr. Sie stammt aus dem **STGE**-Register des Zählers, sonst aus **LTARF**. Für den Verlauf wird sie aus dem gestiegenen Zählwerk abgeleitet.

Die **Farbe von morgen** gibt es auf zwei Wegen:
- **RTE** kündigt sie gegen 10:40 Uhr an. Das Add-on liest sie aus den öffentlichen Open Data von RTE (Quelle der Seite „Calendrier Tempo“ auf services-rte.com) und zeigt sie als „Blanc (annonce RTE)“ an.
- **Der Zähler** erhält sie von Enedis erst **um 20 Uhr**, an manchen Tagen gar nicht. Sobald er sie hat, wird seine Farbe angezeigt.

Der Tarif jeder Halbstunde wird durch das steigende Zählwerk bestimmt. Die Nebenzeiten folgen also exakt dem Zähler, auch bei Tarifen mit saisonalen Zeitfenstern.

---

## Netzsignale (Reiter Tempo et réseau)

Jedes Signal wird direkt an seiner öffentlichen Quelle gelesen, ohne Konto und ohne weitere Integration:

| Karte | Quelle | Inhalt |
|---|---|---|
| **Tempo** | RTE, Open Data | Farbe heute und morgen, verbrauchte und verbleibende blaue, weiße und rote Tage der Saison |
| **EJP** | EDF, API der Website particulier.edf.fr | Heute, morgen, ausgelöste und verbleibende Tage der Saison (22 Tage vom 1. November bis 31. März), letzte EJP-Tage. Dieser echte Kalender dient auch dem Vergleich der EJP-Tarife |
| **PP-Tage** | RTE, PP-Signale des Kapazitätsmechanismus | Heute, morgen und übermorgen (PP, nicht PP, ausstehend), nächste erwartete Ankündigung, gemeldete Tage von 22 (davon 6 vor dem 31. Dezember), Saisondaten und Ankündigungsregeln (T-2 mittags, T-1 9:30 Uhr, nicht PP am Vortag um 19 Uhr; nie an Wochenenden, Feiertagen, 24. und 31. Dezember) |
| **EcoWatt** | RTE | Stündliches Signal: CO₂-arme Erzeugung, keine Warnung, angespanntes System, mögliche Abschaltungen. Ohne Konto: die Prognose T bis T+3 wie auf RTEs Website **monecowatt.fr** gelesen, vergangene Tage aus Open Data (ODRÉ). Wird für einen Tag kein Signal veröffentlicht, gilt „keine Warnung“, wie auf der Website (markiert „par défaut“). Mit einem kostenlosen Schlüssel der RTE-API „Ecowatt“ (Option `rte_ecowatt_cle`) wird stattdessen die API genutzt |
| **CO₂-Intensität** | RTE éCO2mix, Open Data | gCO₂eq/kWh des französischen Netzes viertelstündlich, CO₂-armer und fossiler Anteil, 24-h-Minimum und -Maximum, Stundenkurve und CO₂ deines heutigen Verbrauchs |
| **Status der Enedis-Dienste** | DataHub-Seite von Enedis | Die 8 Data-Connect-Produktions-APIs. Eine Enedis-Störung hält Linky TIC nicht auf, da es den Zähler liest |

Die Daten werden je nach Quelle alle 15 bis 60 Minuten neu gelesen, die Schaltfläche **Actualiser** liest sie sofort. Antwortet eine Quelle nicht, behält die Karte ihre letzten Daten und weist darauf hin.

## Verlauf vor dem ZLinky (EDF-Archiv)

Das Archiv „Télécharger mes données“ aus dem EDF-Kundenbereich enthält:

| Datei | Verwendung |
|---|---|
| `mes-puissances-atteintes-30min` | Enedis-Halbstundenkurve über 2 Jahre: die Tage werden mit TIC-Genauigkeit rekonstruiert |
| `mes-index-elec` | Tägliche Tempo-Zählwerke über 3 Jahre: sie liefern die Farbe jedes Tages und decken die Tage vor der Kurve ab |
| `ma-puissance-max` | Höchstleistung jedes Tages |
| `ma-conso-quotidienne` | Nur zur Kontrolle (auf die kWh gerundete Werte) |

Der Verlauf schließt **lückenlos** an die ersten ZLinky-Messwerte an, die nie ersetzt werden. Ein neuer Import ersetzt den vorherigen. Die Dateien verlassen das Add-on nicht.

### Kein EDF-Kunde: tägliche Enedis-Dateien

Auf der Enedis-Website („Mon compte“ › Mes données) deine **täglichen** Daten herunterladen: eine Excel-Datei `.xlsx` oder ein als CSV gespeichertes Blatt (eine Zeile `tt/mm/jjjj;wert` pro Tag), dann in **Réglages › Données et sauvegardes › Importer l'historique Enedis** ablegen. Werte in kWh oder Wh, Verbrauch oder kumulierte Zählerstände: alles wird erkannt.

- Der **Verbrauch** wird bei der **Option Base** übernommen. Bei Nebenzeiten oder Tempo lässt sich eine Tagessumme nicht auf Neben-/Hauptzeit oder Farben aufteilen: dafür besser das EDF-Archiv nutzen, das die Kurve enthält.
- Die **eingespeiste Erzeugung** (Solaranlage) wird bei allen Optionen übernommen.
- Nur Tagessummen sind bekannt: Kurve und Höchstleistung dieser Tage bleiben leer. Der Zählerstand wird rückwärts ab dem ersten ZLinky-Messwert (oder dem EDF-Import) bis zum ersten fehlenden Tag der Datei rekonstruiert.

## Solarerzeugung und EDF-OA-Vergütung

Veröffentlicht dein Zähler das **Einspeisezählwerk** (EAIT, Überschussverkauf), erscheint der Reiter **☀️ Production**: eingespeiste Energie pro Tag (Mitternacht bis Mitternacht), pro Monat und pro **Vertragsjahr** (von einem Jahrestag zum nächsten), mit den **Einnahmen** aus dem Abnahmevertrag. Der Tarif eines OA-Vertrags wird jährlich angepasst: Inbetriebnahmedatum und eine Zeile pro Tarif mit Gültigkeitsdatum eingeben; jeder Tag wird zum an diesem Tag geltenden Tarif vergütet.

Bei der Quelle `ha` die Entität des Einspeisezählwerks in der Option `entite_eait` angeben; mit Zigbee2MQTT wird sie automatisch gelesen. Der MQTT-Export ergänzt dann die Erzeugung (heute, gestern, Monat, Vertragsjahr), die Einnahmen und den **Vergütungstarif**, nutzbar als Rückspeisepreis im Energie-Dashboard von Home Assistant.

### Eigenverbrauch

Der Linky sieht die Solarenergie nicht, die du direkt verbrauchst. Dafür liest Linky TIC die Erzeugung deiner Anlage in Home Assistant: Die Module des **Energie**-Dashboards werden automatisch übernommen, andernfalls gib ihren Energiezähler (kWh) in der Option `entite_production` an (mehrere Zähler: durch Kommas getrennt). Die Einspeisung bleibt das Einspeisezählwerk des Linky, `entite_eait`.

Die Seite Production zeigt dann pro Tag, pro Monat und für das Jahr: Erzeugung, Einspeisung, **Eigenverbrauch**, **Eigenverbrauchsquote**, **Anteil am Bedarf** und **Ersparnis** zum Preis deines Tarifs zur Stunde des Verbrauchs. Der Verlauf stammt aus den Statistiken von Home Assistant, höchstens zwei Jahre. Eine Verbindung zu Home Assistant ist nötig. Mit einer Batterie zählt gespeicherte Energie als Eigenverbrauch.

---

## Exporte

### InfluxDB und VictoriaMetrics (Reiter Exports)

Die Messwerte verwenden das InfluxDB-Line-Protocol, das VictoriaMetrics unter `/write` akzeptiert:

| Messung | Inhalt |
|---|---|
| `linky_tic_jour` | Ein Punkt pro Tag, um Mitternacht Pariser Zeit: kWh, Neben-/Hauptzeit, Kosten, Höchstleistung (Tags `prm`, `couleur`) |
| `linky_tic_heure` | Ein Punkt pro Stunde, Farbe und Tarif: `kwh`, `cout` |
| `linky_tic_courbe` | Ein Punkt pro Halbstunde: `puissance_w`, `kwh`, `cout` (Tags `tarif`, `couleur`) |

Einzutragende Parameter:
- **InfluxDB 1.8**: URL, Datenbank, Benutzer und Passwort.
- **InfluxDB 2.x**: URL, Organisation, Bucket und Token.
- **VictoriaMetrics**: URL (zum Beispiel `http://victoria-metrics:8428`), ggf. Benutzer und Passwort.

Der erste Versand überträgt den gesamten Verlauf. Danach werden bei jedem Durchlauf die letzten 3 Tage erneut gesendet, mindestens alle 15 Minuten. Die Schaltflächen **Tester la connexion** und **Exporter maintenant** prüfen die Konfiguration.

### Sensoren ohne MQTT

Die Karte **Capteurs Home Assistant** (Tab Exports) legt rund sechzig Sensoren an, auch ohne Broker: **MQTT**, **Direct** (vom Add-on geschrieben, nichts zu installieren) oder **YAML** (Text zum Einfügen in `configuration.yaml`). Standardmäßig wird keiner hinzugefügt. Details in der [Dokumentation](linky_tic/DOCS.md) (auf Französisch).

### MQTT

In der Karte **MQTT** des Reiters **Réglages › Exports** werden alle Daten des Add-ons als JSON an einen Broker veröffentlicht, als gespeicherte Nachrichten (retain), unter `<präfix>/<PRM>/` (standardmäßig `linky_tic/<PRM>/`):

| Topic | Inhalt |
|---|---|
| `etat` | Online, Version, Veröffentlichungszeit |
| `instantane` | Leistung, aktueller Tarif und Farben, Zählerstände, heutige Höchstleistung |
| `consommation/aujourdhui`, `hier`, `semaine`, `mois`, `annee` | kWh, Neben-/Hauptzeit, Kosten, Höchstleistung |
| `consommation/7_jours` | Die letzten 7 Tage |
| `mensuel` | Laufender Monat im Vergleich zum Abschlag |
| `reseau/tempo`, `ejp`, `pp`, `ecowatt`, `carbone`, `enedis` | Netzsignale |
| `comparatif` | Dein Tarif, sein Rang und die 5 günstigsten Tarife |
| `prix` | Geltendes Tempo-Preisraster (`BLEU`, `BLANC`, `ROUGE` × `HC`, `HP`, in €/kWh brutto) und monatlicher Grundpreis, nach dem unter **Contrat** gewählten Tarif |

Einstellungen:
- **Broker von Home Assistant (Mosquitto)**: standardmäßig aktiviert, Host, Port und Zugangsdaten liefert der Supervisor. Für einen anderen Broker deaktivieren (Host, Port, Benutzer, Passwort, TLS).
- **Präfix**, **QoS**, **retain** und **Veröffentlichungsintervall** (standardmäßig 5 Minuten).

Die Schaltflächen **Tester la connexion** und **Publier maintenant** prüfen den Versand. Die Karte **Messages MQTT** liest den Broker zurück und zeigt die Nachrichten nach Kategorie.

#### Home-Assistant-Discovery

Standardmäßig aktiviert, veröffentlicht das Kästchen **Découverte Home Assistant** auch MQTT-Discovery-Nachrichten: Home Assistant legt das Gerät **„Linky TIC“** mit rund sechzig Entitäten an (Leistung und Auslastung, Tempo-Farben heute und morgen, Zählerstände, Verbrauch und Kosten pro Tag, Woche, Monat und Jahr, geschätzte Monatsrechnung, Abschlagssaldo und geschätzte Nachzahlung, Empfehlung zur Vertragsleistung, verbleibende Tempo-, EJP- und PP-Tage, EcoWatt, CO₂-Intensität, Status der Enedis-APIs, Rang deines Tarifs und mögliche Ersparnis, TIC online, Version). Bei Tempo sind die Zählwerke nach Farbe und Tarif benannt („Index HC Bleu“…); sonst EASF01 bis EASF06, standardmäßig deaktiviert. Das Einspeisezählwerk (EAIT) erscheint nur, wenn der Zähler eines hat.

Die Entität **aktueller kWh-Preis** (€/kWh brutto, aktuelle Farbe und Stunde, nach deinem Raster) kann im Energie-Dashboard als „Entität mit aktuellem Preis“ gewählt werden: Home Assistant bewertet dann auch den Verbrauch jedes erfassten Geräts (smarte Steckdosen…). Discovery-Konfigurationen werden nur bei Änderungen erneut gesendet, mindestens einmal pro Stunde.

Saldo und Nachzahlung richten sich nach dem im Reiter **Consommation** eingestellten **Periodenbeginn** (Tag deiner Jahresrechnung).

- Die Konfigurationen werden unter `<discovery-präfix>/<komponente>/linky_tic_<PRM>/<entität>/config` veröffentlicht (Präfix standardmäßig `homeassistant`), immer als gespeicherte Nachrichten.
- Das Deaktivieren des Kästchens löscht diese Konfigurationen bei der nächsten Veröffentlichung: das Gerät verschwindet aus Home Assistant.
- **retain** aktiviert lassen: sonst bleiben die Entitäten nach einem Neustart von Home Assistant „unbekannt“, bis zur nächsten Veröffentlichung.

Bei einem **externen Broker**, der über eine Mosquitto-Bridge (`bridge.conf`) an Home Assistant weitergeleitet wird, beide Topic-Familien hereinlassen (die MQTT-Karte zeigt diese Zeilen mit deiner PRM):

```conf
topic linky_tic/<PRM>/# in 0
topic homeassistant/+/linky_tic_<PRM>/+/config in 0
```

### Grafana

Für eine direkte Verbindung zur Datenbank:
1. Option `grafana_password` setzen.
2. Port **5432** im Abschnitt Netzwerk öffnen.
3. In Grafana eine **PostgreSQL**-Datenquelle mit Host `<IP von Home Assistant>:5432`, Datenbank `linky_tic`, Benutzer `grafana_ro` und diesem Passwort hinzufügen, ohne SSL.

Der Zugriff ist schreibgeschützt, auf alle Datentabellen (`jour`, `conso_horaire`, `courbe_30min`, `releve`, `grille_prix`, `mensualite`, `taux_taxes`…). Er ist auf das lokale Netz beschränkt.

**Fertiges Dashboard zum Importieren**: [`grafana/linky-tic.json`](grafana/linky-tic.json) (*Dashboards › Neu › Importieren*, dann die PostgreSQL-Quelle wählen). Es zeigt Verbrauch und Kosten des Zeitraums, den Nebenzeitanteil, den täglichen Verbrauch in NT/HT, die Tage nach Farbe und den Tempo-Kalender, die monatlichen Kosten, die tägliche Höchstleistung und die Halbstunden-Lastkurve.

### Tarifvergleicher von JC144

Der Reiter **Courbe 30 min** exportiert eine Datei `conso-courbe-30min_<PRM>_<start>-<ende>.csv` im Format des [Vergleichers von JC144](https://github.com/JC144/EDF_Simulateur_Prix). Nur vollständige Tage werden exportiert. Datei nicht umbenennen.

---

## Daten und Sicherungen

- Die **PostgreSQL-17**-Datenbank liegt in `/data/postgres`. Sie wird nie bereinigt, übersteht Updates und ist Teil der Home-Assistant-Sicherungen.
- Die Sicherung des Add-ons erfolgt **im laufenden Betrieb**: unmittelbar davor wird die Datenbank per `pg_dump` (konsistente Kopie) nach `/data/sauvegarde_ha` kopiert; die PostgreSQL-Dateien, die sich während der Kopie ändern, werden nicht gesichert. Nach einer Wiederherstellung baut das Add-on die Datenbank beim Start aus dieser Kopie neu auf.
- **Watchdog**: Der Supervisor fragt `/api/sante` ab (Oberfläche und Datenbank) und startet das Add-on neu, wenn es nicht mehr antwortet.
- **TIC online**: Der Reiter **Réglages › Compteur** und die MQTT-Entität „TIC en ligne“ melden einen stummen ZLinky (seit 15 Minuten kein Wert oder ZLinky in Home Assistant nicht verfügbar).
- Nach einem Stopp werden verpasste Messwerte aus dem Home-Assistant-Verlauf nachgeholt, innerhalb seiner Aufbewahrungsdauer (standardmäßig 10 Tage). Darüber hinaus liefern die stündlichen Zählerstatistiken korrekte Tage, aber keine Halbstundenkurve.

---

## Datenbank korrigieren

Im Reiter **Réglages › Données et sauvegardes**, Karte „Corriger la base“. Jede Korrektur ist gezielt, wird protokolliert und von einer Neuberechnung der betroffenen Tage gefolgt:
- **Tempo-Farbe eines Tages**: sie wird erzwungen, hat Vorrang vor der des Zählers und kann entfernt werden, um zur gemessenen Farbe zurückzukehren.
- **Messwerte eines Zeitraums**: die Messwerte einer Größe (Zählwerk, Leistung, Kurve, STGE…) zwischen zwei Zeitpunkten anzeigen und Ausreißer löschen. Die Tage werden durch Interpolation zwischen den verbleibenden Messwerten neu berechnet.
- **Neuberechnung** eines gewählten Zeitraums.

**Vollzugriff**: Mit der Option `admin_password` und Port 5432 **pgAdmin** oder **DBeaver** mit `<IP von Home Assistant>:5432` verbinden, Datenbank `linky_tic`, Benutzer `linky_admin` und dieses Passwort. Lese- und Schreibzugriff auf alle Tabellen, nur im lokalen Netz. Ein Fehler kann die Daten beschädigen: vorher die Datenbank herunterladen.

## Datenbank sichern

- **Home-Assistant-Sicherungen**: die Datenbank ist bereits enthalten. Home Assistant kann sie an **Google Drive**, **OneDrive**, **Home Assistant Cloud** oder ein **NAS (Synology…) per SMB oder NFS** senden, unter *Einstellungen › System › Backups*.
- **Datenbank herunterladen** (Reiter **Réglages › Données et sauvegardes**): eine Datei `linky_tic_JJJJMMTT-HHMM.sql.gz` (komprimierter SQL-Export per `pg_dump`), zum Aufbewahren auf einem PC. Sie ist überall lesbar und wiederherstellbar, auch ohne Home Assistant.
- **Wiederherstellen**: diese Datei in derselben Karte ablegen. Die Wiederherstellung erfolgt ganz oder gar nicht: bei einem Fehler bleibt die Datenbank unverändert. Die aktuelle Datenbank wird zuvor nach `/data/sauvegardes/avant_restauration.sql.gz` kopiert.
- **Automatische Sicherungen**: bis zu 20 Ziele, jedes mit eigener Häufigkeit und Anzahl von Kopien (standardmäßig 24 h und 7 Kopien). Die Datenbank wird gleichzeitig an alle gesendet; ein Ausfall stört die anderen nicht. Die Verbindung ist direkt, ohne Einstellung in Home Assistant:
  - **CIFS / SMB** (Synology, OpenMediaVault, Windows…): `\\192.168.1.22\Freigabe\linky_tic`, mit Benutzer und Passwort.
  - **NFS**: `192.168.1.22:/volume1/Freigabe/linky_tic`. Der Server muss der IP-Adresse von Home Assistant Lesen und Schreiben erlauben.
  - **Laufwerk oder Ordner**: ein USB-Laufwerk oder eine bereits eingebundene Freigabe, zum Beispiel `/share/USB/linky_tic`.
  - **Automatischer Upload per WebDAV**: zu einem **Synology** (Paket *WebDAV Server*, HTTPS-Port 5006), **Nextcloud** (`https://…/remote.php/dav/files/<benutzer>/<ordner>/`), ownCloud, Box oder pCloud. Du legst die Häufigkeit (standardmäßig 24 h) und die Anzahl der behaltenen Kopien fest (standardmäßig 7, die ältesten werden gelöscht). Die Schaltflächen **Tester** und **Envoyer maintenant** befinden sich in derselben Karte. Ein Kästchen erlaubt selbstsignierte Zertifikate.

---

## Bekannte Einschränkungen

- Das STGE-Register muss hexadezimal veröffentlicht werden, zum Beispiel `833AD401`.
- Beim ZLinky werden STGE, LTARF, NGTF, SMAXSN-1, PREF und DATE nicht spontan gesendet (schreibgeschützte Attribute). Zählwerke, SMAXSN, SINSTS und CCASN schon. Die Höchstleistung stammt daher aus SMAXSN, und ein Wert, der bei der Rückkehr des ZLinky (nach „unavailable“) erneut veröffentlicht wird, legt die Tempo-Farbe nicht fest.
- Die Optionen **Tempo**, **Nebenzeiten (HC/HP)** und **Base** werden unterstützt (0.8.0). Die Zähleroptionen EJP, Wochenende oder saisonal noch nicht: in `option_tarifaire` die nächstliegende wählen.
- Außerhalb von Tempo übernimmt der Import der EDF-Dateien die Halbstundenkurve mit den Nebenzeiten Ihres Vertrags (vor dem Import zu prüfen), aber nicht die täglichen Zählerstände der Datei.

---

## Entwicklung

### Architektur

```
ZLinky ──► Zigbee2MQTT oder ZHA ──► HA-Entitäten ──► WebSocket-API (Zustand, Verlauf, Statistiken)
                                                         │
                   RTE Open Data (Farbe von morgen) ─────┤
                   Katalog linky-tic-offres ─────────────┤
                                                         ▼
                              Add-on Linky TIC (Python 3.12, aiohttp, asyncpg)
                              ├─ Rohmesswerte ───────────► PostgreSQL 17 (/data, nie bereinigt)
                              ├─ Berechnung: Halbstunden → Stunden → Tage, Farben, Kosten, Höchstleistung
                              ├─ Sensor ─────────────────► POST /api/states
                              ├─ Energie-Statistiken ────► recorder/import_statistics
                              ├─ Exporte ────────────────► InfluxDB, VictoriaMetrics
                              └─ Oberfläche (Ingress 8099, direkt 8100)
```

| Datei (`linky_tic/app/linky_tic/`) | Rolle |
|---|---|
| `stge.py`, `tarifs.py` | Dekodierung von STGE und LTARF, Tempo-Tag, Farbe von morgen |
| `decoupage.py`, `moteur.py` | Messwerte → Halbstunden, Stunden, Tage; Farben, Kosten, Höchstleistung |
| `format_carte.py` | Sensorattribute im Kartenformat |
| `historique.py`, `ha.py` | Home-Assistant-Client, Lesen von Verlauf und Statistiken |
| `source_mqtt.py` | Liest den ZLinky direkt aus Zigbee2MQTT (Option `source: mqtt`), ohne Home Assistant |
| `config.py`, `configuration.py` | Add-on-Optionen; Einrichtungsassistent außerhalb von Home Assistant OS (LXC-Container…) |
| `service.py` | Import, Echtzeit, periodische Berechnung, Veröffentlichung, Exporte, RTE |
| `rte.py` | Tempo-Farben aus RTE Open Data |
| `mensuel.py`, `facturation.py` | Monatsbilanz, Abschläge, Rechnungsaufschlüsselung, Umrechnung netto → brutto |
| `offres.py`, `catalogue_offres.py` | Tarifkatalog, Beiträge, Prüfung |
| `prix.py` | Datierte Preistabellen: an jedem Tag gültiger Preis |
| `import_edf.py` | Lesen des EDF-Archivs und Rekonstruktion der Zählerstände |
| `import_enedis.py` | Lesen der täglichen Enedis-Dateien (.xlsx, .csv) |
| `logement.py` | Geschätztes Energielabel der Wohnung (französische DPE-Skala) |
| `production.py` | Täglich eingespeiste Erzeugung und Einnahmen aus dem Abnahmevertrag (EDF OA) |
| `mqtt_export.py` | MQTT-Export: Topics, Veröffentlichung, Lesen gespeicherter Nachrichten |
| `exports.py`, `jc144.py` | Line Protocol (InfluxDB, VictoriaMetrics), CSV für JC144 |
| `signaux.py` | Tempo (Saison), EJP (EDF), EcoWatt, CO₂-Intensität (éCO2mix), Status der Enedis-Dienste |
| `puissance.py` | Vertragsleistung: Tage nahe der Grenze, Empfehlung (beibehalten, senken oder eine Stufe erhöhen) |
| `notifications.py` | Home-Assistant-Benachrichtigungen, jede Warnung nur einmal gesendet |
| `comparatif.py` | Vergleich: Aufteilung des Verbrauchs, Preise je Tariftyp, Rangliste und Differenzen |
| `sauvegarde.py` | Export (`pg_dump`), Wiederherstellung (`psql`), WebDAV-Upload mit Rotation |
| `demo.py` | Demo-Modus: fiktiver Tempo-Kalender und Kurve, simulierter Home-Assistant-Client, PC-Demo |
| `db.py`, `migrations/` | PostgreSQL-Datenbank und Migrationen |
| `web.py`, `web/` | JSON-API und Oberfläche (HTML, JS und CSS ohne Abhängigkeiten) |

### Tests

```powershell
cd linky_tic\app
py -3.12 -m venv ..\..\.venv
..\..\.venv\Scripts\python -m pip install -e ".[dev]"
..\..\.venv\Scripts\python -m pytest -q
```

- **Abgedeckte Logik**: STGE, Aufteilung (inkl. Zeitumstellungen), Kosten mit datierten Preisrastern, Sensorformat, Verlauf, Abschläge, Abrechnung, Katalog, Exporte, JC144-CSV, EDF-Import, Preiseingabe, Farbe von morgen, Demo-Modus, Korrekturen, Export und Wiederherstellung (echtes PostgreSQL), WebDAV-Upload (Fake-Server).
- **Echte Daten**: echte ZLinky-Zählerstände von November und Dezember 2026, verglichen mit Enedis-Daten, mit weniger als 0,2 kWh und 5 Cent Abweichung pro Tag.
- **Echte Datenbank**: `test_base_postgres.py` startet ein portables PostgreSQL (`pgserver`) oder nutzt `LINKY_TIC_TEST_DSN`.

Die CI (`.github/workflows/build.yml`) führt die Tests aus und baut dann das Image für amd64 und aarch64. Auf `main` veröffentlicht sie die Images einer neuen Version aus `config.yaml` auf ghcr.io (`ghcr.io/marlboro62/amd64-linky-tic` und `aarch64-linky-tic`); eine bereits veröffentlichte Version wird nie überschrieben. Sie prüft auch das AppArmor-Profil (`linky_tic/apparmor.txt`): Der Test der Hot-Sicherung läuft erneut im eingeschränkten Container, und jede Verweigerung lässt die CI scheitern.

### Online-Demo

Die GitHub-Pages-Demo (`demo/`) ist ein Schnappschuss der lokalen Demo: [`.github/scripts/demo_en_ligne.py`](.github/scripts/demo_en_ligne.py) sammelt die Anfragen der Oberfläche aus dem Demo-Protokoll, speichert jede Antwort in `demo/donnees/` und kopiert die Oberfläche mit [`demo-en-ligne.js`](.github/scripts/demo-en-ligne.js), das die Uhr einfriert und diese Antworten ausliefert. Zum Neuerzeugen:

```powershell
cd linky_tic\app
$env:LINKY_TIC_DEMO_SOLAIRE = "1"   # mit der fiktiven Solarproduktion
..\..\.venv\Scripts\python -m linky_tic.demo > demo.log 2>&1   # in einem anderen Terminal, offen lassen
cd ..\..
.venv\Scripts\python .github\scripts\demo_en_ligne.py --journal linky_tic\app\demo.log --onglets
```

### Versionen

Aktuelle stabile Version: [die zuletzt veröffentlichte](https://github.com/Marlboro62/linky-tic-addon/releases/latest). Die Nummer ist dieselbe in `config.yaml`, `__init__.py`, `pyproject.toml` (PEP-440-Form) und `CHANGELOG.md`. Details zu jeder Version, Betas eingeschlossen, stehen in [linky_tic/CHANGELOG.md](linky_tic/CHANGELOG.de.md).

---

## Unterstützung und Lizenz

Rückmeldungen und Vorschläge sind in den [Issues](https://github.com/Marlboro62/linky-tic-addon/issues) willkommen. Wenn dir das Add-on hilft, freut sich der Autor über einen [Kaffee](https://www.buymeacoffee.com/Marlboro62) oder ein [Ko-fi](https://ko-fi.com/M4M2QL45X).

Lizenz: proprietär, alle Rechte vorbehalten. Private, nicht kommerzielle Nutzung ist erlaubt; jede andere Nutzung (Änderung, Weitergabe, Übernahme des Codes, kommerzielle Nutzung) erfordert die schriftliche Zustimmung des Autors. Details und Historie in [LICENSE](LICENSE) (auf Französisch). Linky TIC ist weder mit Enedis, RTE, EDF noch LiXee verbunden.
