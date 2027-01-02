<p align="center">
  🇫🇷 <a href="README.md">Français</a> · 🇬🇧 <strong>English</strong> · 🇩🇪 <a href="README.de.md">Deutsch</a> · 🇪🇸 <a href="README.es.md">Español</a> · 🇷🇺 <a href="README.ru.md">Русский</a> · 🇸🇦 <a href="README.ar.md">العربية</a>
</p>

<p>
  ☕ <strong>If this add-on is useful to you, you can support the project:</strong>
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
    alt="Support the project on Ko-fi"
    height="45"
    style="display: block; border: 0;"
  ></a>
</div>

<p align="center"><img src="linky_tic/logo.png" alt="Linky TIC" width="250"></p>

# Linky TIC

[![Version](https://img.shields.io/github/v/release/Marlboro62/linky-tic-addon?label=version&color=41BDF5)](linky_tic/CHANGELOG.en.md)
[![License](https://img.shields.io/badge/license-personal%20use-lightgrey.svg)](LICENSE)
[![CI](https://img.shields.io/github/actions/workflow/status/Marlboro62/linky-tic-addon/build.yml?branch=main&label=CI)](https://github.com/Marlboro62/linky-tic-addon/actions/workflows/build.yml)
[![Home Assistant OS](https://img.shields.io/badge/Home%20Assistant-add--on-41BDF5.svg)](https://www.home-assistant.io/addons/)
![Architectures](https://img.shields.io/badge/arch-amd64%20%7C%20aarch64-blue.svg)
[![Commit activity](https://img.shields.io/github/commit-activity/y/Marlboro62/linky-tic-addon)](https://github.com/Marlboro62/linky-tic-addon/commits/main)
[![Live demo](https://img.shields.io/badge/demo-online-4ade80.svg)](https://marlboro62.github.io/linky-tic-addon/demo/)

Home Assistant add-on that tracks **your Tempo electricity consumption from the Linky meter's TIC alone**, read by a **LiXee ZLinky**. It gives daily consumption, off-peak and peak hours per colour, costs, maximum power, the half-hourly load curve, monthly instalment tracking and an estimated bill breakdown.

> **About this translation.** Linky is the smart meter of the French grid operator Enedis, and the add-on targets French electricity offers (EDF Tempo, EJP, off-peak hours…). **The add-on interface is in French.** Tab and button names are given below in French, in bold, so you can find them on screen.

[![Add the repository to Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FMarlboro62%2Flinky-tic-addon)

---

## Overview

### 🌐 [Try the live demo](https://marlboro62.github.io/linky-tic-addon/demo/)

The full interface, in your browser, with nothing to install: one year of **fictitious data** (PRM `00000000000000`), every tab, frozen at capture time. Actions (save, import, publish…) are disabled.

Screenshots of the **demo mode** (fictitious data, PRM `00000000000000`). You can run the same demo in the add-on or on a PC, see [Demo mode](#demo-mode).

| Dashboard | Consumption |
|---|---|
| ![Dashboard](docs/captures/accueil.png) | ![Consumption](docs/captures/conso.png) |
| **Monthly view and instalment** | **Offer comparison** |
| ![Monthly](docs/captures/mois.png) | ![Comparison](docs/captures/comparatif.png) |
| **Grid: Tempo, EJP, PP, EcoWatt, carbon** | **Subscribed power** |
| ![Grid](docs/captures/reseau.png) | ![Power](docs/captures/puissance.png) |
| **30-minute curve** | **Imports, corrections, backups** |
| ![30-minute curve](docs/captures/courbe.png) | ![Imports, corrections, backups](docs/captures/etat.png) |
| **Days** | **Solar production and buy-back** |
| ![Days](docs/captures/jours.png) | ![Solar production and buy-back](docs/captures/production.png) |
| **Contract and price grids** | **Offer catalogue** |
| ![Contract and price grids](docs/captures/prix.png) | ![Offer catalogue](docs/captures/offres.png) |
| **Exports: InfluxDB, VictoriaMetrics, MQTT** | **Consumption per appliance** |
| ![Exports: InfluxDB, VictoriaMetrics, MQTT](docs/captures/exports.png) | ![Consumption per appliance](docs/captures/appareils.png) |
| **Estimated energy label** | |
| ![Estimated energy label](docs/captures/etiquette.png) | |

---

## Why Linky TIC

| | Linky TIC | Online service (Enedis API) |
|---|---|---|
| Source | The meter itself, through the TIC | Enedis data, one day later |
| Delay | Real time | The next day |
| Account, consent, quota | None | Account, Enedis consent, quotas |
| Off-peak/peak per colour | Real meter registers (EASF01 to 06) | Often simulated from the curve |
| Tempo colour | Meter STGE register, otherwise RTE open data | Third-party service |
| History | Local PostgreSQL database, never purged | Depends on the service |
| Dependencies | No other integration | Gateway, account, token |

In short:
- **Everything stays at home**: readings and calculations stay in an embedded PostgreSQL database, included in Home Assistant backups.
- **Accurate to the kWh**: over one year of EDF Tempo bills, the gap is 2 kWh out of 4,067 kWh and €1.68 out of €861 incl. VAT.
- **Full history**: EDF's "Télécharger mes données" archive covers the days before the ZLinky, up to 3 years back.
- **Compatible**: the published sensor follows the format expected by the [content-card-linky-new](https://github.com/Marlboro62/content-card-linky-new) card, and the add-on feeds the Home Assistant Energy dashboard.

---

## Features

### Interface ("Linky TIC" panel in the sidebar)

| Tab | Content |
|---|---|
| **Accueil** (dashboard) | Yesterday, the week, the month and the year, yesterday's max power and the last 30 days per colour and rate |
| **Consommation › Années, Mois** (consumption) | Totals **per calendar year** and, below, **per contract period** (restarting each year on the contract date, e.g. 13/10), in kWh or €, with: change vs. previous year, off-peak/peak and colour split, monthly comparisons, 12-month off-peak/peak and power peaks |
| **Consommation › Jours** (days) | Day-by-day detail, per colour and rate, exportable to CSV |
| **Consommation › Courbe 30 min** (30-min curve) | Linky load curve (CCASN), with an export for **JC144's offer comparator** |
| **Consommation › Appareils** (appliances) | kWh and cost of **each device** of Home Assistant's Energy dashboard, per contract, per calendar year or over any period, with off-peak/peak and Tempo colour detail. Optional: `page_appareils` option |
| **☀️ Production** | With solar panels: **self-consumption** (production, export, rate, savings); production per day, month and **contract year**, and **EDF OA buy-back income** from your dated tariffs |
| **Budget › Bilan mensuel** (monthly) | Each month compared with the **instalment paid** (Saving, Normal or Overrun status, running balance, estimated adjustment) and **estimated bill breakdown** (energy excl. VAT, excise duty, subscription, VAT) |
| **Budget › Mon offre** (contract) | Choice of supplier, offer and power from the catalogue, with the full price and subscription history, or manual entry of bill prices (incl. or excl. VAT) |
| **Budget › Comparer** (comparison) | Your real consumption priced at the current rate of **every offer in the catalogue** (Base, off-peak/peak, Tempo, EJP, weekend, seasonal, Flex), subscription included, ranked from cheapest to most expensive. **Your offer is placed in the ranking**, with the difference over the period and **per instalment** |
| **Budget › Catalogue** (offers) | Shared offer catalogue, and **AI mode** to suggest new ones |
| **Tempo et réseau** (grid) | **Tempo** (today, tomorrow, days left in the season), **EJP** (EDF calendar, days called and left), **PP days** (RTE peak periods), hourly **EcoWatt**, grid **carbon intensity** (éCO2mix, fossil share, 24-h low and high, household CO₂) and **Enedis service status** |
| **Logement › Étiquette énergie** (energy label) | Estimated A to G rating from your actual consumption, floor area, heating (electric, wood, gas, oil…) and hot water. **Not an official DPE** |
| **Logement › Puissance** (max power) | Max power of each day and its time, compared with the subscribed power |
| **Réglages › Exports** | Sending to **InfluxDB** (1.8 and 2.x), **VictoriaMetrics** and an **MQTT broker** (all data as JSON), with a viewer for published messages |
| **Réglages › Compteur, Données et sauvegardes** (status) | Meter, database, **EDF or Enedis history import**, database **corrections**, **export, restore and automatic upload** of the database, published sensor, log |
| **Réglages › Aide et contact** | Report a problem, suggest an idea, contact the author or support the project |

The header shows today's and tomorrow's colour, any red day already announced, the TIC status, the current rate and the load against the subscribed power. Pages are grouped into menus, **at the top or on the left** as you prefer. One button at the top right sets the theme: automatic (follows Home Assistant), dark or light.

### In Home Assistant

- **Sensor** `sensor.tic_linky_<PRM>_consumption`, in the format expected by the `content-card-linky-new` card: daily consumption, off-peak/peak, costs, max power, 30-min curve and Tempo colours.
- **Notifications** (**Réglages › Alertes** tab): red or white Tempo day tomorrow, PP or EJP day tomorrow, orange or red EcoWatt, instalment exceeded, power close to the limit (daily max above an adjustable threshold), silent ZLinky. Each alert is sent only once, as a persistent notification or to the mobile app (`notify.mobile_app_…`).
- **End of Tempo season** (**Tempo et réseau** tab): share of upcoming working days that will be red until 31 March (and of possible white days), based on the days left.
- **Subscribed power** (**Logement › Puissance**): one-year maximum, days above 90 % and 100 %, advice (keep, lower or raise one step) and the yearly subscription difference for your offer.
- **Energy dashboard**: external statistics `linky_tic:conso_<colour>_<hc|hp>` (kWh) and `linky_tic:cout_<colour>_<hc|hp>` (€). They give six consumption sources, each with its cost.

---

## Demo mode

To try or show Linky TIC without a ZLinky, on **one year of fictitious data**: a credible Tempo calendar (22 red days, 43 white), a 9 kVA electrically heated home, the EDF Tempo offer from the catalogue and instalments. A banner reminds you that everything is fictitious, with PRM `00000000000000`.

- **Online**: [marlboro62.github.io/linky-tic-addon/demo](https://marlboro62.github.io/linky-tic-addon/demo/), nothing to install (frozen snapshot, actions disabled).
- **In the add-on**: tick the `mode_demo` option and restart. Data goes to a separate database (`linky_tic_demo`): your real database is untouched, and nothing is read from or written to Home Assistant. Untick the option to get your data back.
- **On a PC** (Python 3.12), from the repository:
  ```powershell
  cd linky_tic\app
  py -3.12 -m venv ..\..\.venv
  ..\..\.venv\Scripts\python -m pip install -e ".[dev]"
  ..\..\.venv\Scripts\python -m linky_tic.demo
  ```
  Then open http://localhost:8099. A portable PostgreSQL (`pgserver`) starts in a temporary folder, deleted on exit (Ctrl+C). Generating the year of data takes less than a minute. To use your own PostgreSQL: `LINKY_TIC_DEMO_DSN=postgresql://…`. To change the port: `PORT_WEB`. To add fictitious solar panels (Production tab): `LINKY_TIC_DEMO_SOLAIRE=1`.

---

## Requirements

- A Linky in **standard TIC mode**, and a **LiXee ZLinky** paired in **Zigbee2MQTT** or **ZHA**.
- The ZLinky entities **enabled** in Home Assistant (some are disabled by default):

  | TIC value | Role | Default entity (Zigbee2MQTT, device named `lixee`) |
  |---|---|---|
  | EASF01 to EASF06 | Registers Blue off-peak, Blue peak, White off-peak, White peak, Red off-peak, Red peak | `sensor.lixee_easf01` … `sensor.lixee_easf06` |
  | EAST | Total register | `sensor.lixee_east` |
  | LTARF, NGTF | Current rate, calendar name | `sensor.lixee_current_price`, `sensor.lixee_current_tarif` |
  | STGE | Status register (today's and tomorrow's colour) | `sensor.lixee_status_register` |
  | SMAXSN, SMAXSN-1 | Max power today and yesterday | `sensor.lixee_smaxsn`, `sensor.lixee_smaxsn_1` |
  | SINSTS, CCASN | Instantaneous power, load curve | `sensor.lixee_sinsts`, `sensor.lixee_ccasn` |
  | PREF, PRM | Subscribed power, PRM number | `sensor.lixee_pref`, `sensor.lixee_site_id` |

  With ZHA, or if your device has another name, set your entities in the options.
- The Home Assistant **recorder**, active by default: the history already recorded is imported on first start.

---

## Installation

1. Add the repository to Home Assistant in one click:

   [![Add the repository to Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FMarlboro62%2Flinky-tic-addon)

   or by hand: **Settings › Add-ons › Add-on store › ⋮ › Repositories**, then add:
   ```
   https://github.com/Marlboro62/linky-tic-addon
   ```
2. Install **Linky TIC**. Home Assistant downloads the ready-made image from ghcr.io, nothing to build (Home Assistant OS or Supervised, on amd64 or aarch64).
3. Check the options (see below), then start the add-on and enable **Show in sidebar**.

**Updates**: **Add-on store › ⋮ › Check for updates**, then install the new version.

**Try the betas** (optional): add the `https://github.com/Marlboro62/linky-tic-addon#beta` repository in the store. “Linky TIC (bêta)” installs **next to** the stable version, with its own database and settings. To avoid writing twice, it publishes neither the card sensor nor the Energy statistics unless you turn these options on.

**Zigbee2MQTT on another server**: with the `source: mqtt` option, Linky TIC reads the ZLinky **directly from the Zigbee2MQTT topic** (default `zigbee2mqtt/Lixee`), with the broker and credentials from the `zlinky_mqtt_*` options. Home Assistant is still used for the sensor, Energy statistics and notifications.

**Proxmox (LXC)**: install Linky TIC in a container, in one command and with no questions, with [linky-tic-proxmox](https://github.com/Marlboro62/linky-tic-proxmox). The first time you open the interface, the **Configuration** tab asks where to read the ZLinky (Zigbee2MQTT or Home Assistant); Home Assistant is optional there.

**Synology (DSM)**: Linky TIC installs as a package on a Synology NAS. Download the `.spk` file for your NAS from the [version 3.0.2 page](https://github.com/Marlboro62/linky-tic-addon/releases/tag/v3.0.2):

| Your NAS | DSM | File to use | Install first |
|---|---|---|---|
| 64-bit Intel or AMD processor | 7.0 and 7.1 | `…_dsm7.0-7.1_x86_64.spk` | **Docker** (Package Center) |
| 64-bit Realtek or Marvell ARM processor, without Docker | 7.2 and later | `…_sans-docker_dsm7.2+_arm64.spk` | **Python 3.12**, from the [SynoCommunity](https://packages.synocommunity.com/) source |
| 64-bit Intel or AMD processor | 7.2 and later | No package: use the `docker-compose.yml` below in **Container Manager › Project** (not tested) | **Container Manager** |

- In **Package Center**, click **Manual Install** and choose the file. DSM warns that the package does not come from Synology: this is expected.
- Open Linky TIC from the DSM menu, or at `http://NAS_ADDRESS:8099`: the **Configuration** tab asks where to read the ZLinky. Home Assistant is optional there.
- Update: install the new `.spk` file the same way; data and settings are kept. Before uninstalling, download the database (**Réglages › Données et sauvegardes › Sauvegarder la base**).
- Without Docker, sending backups to an **NFS** share is not available.
- Tried with DSM 7.1.1 (with Docker) and DSM 7.4 (without Docker).

**Docker (Home Assistant Container)**: without the Supervisor, Home Assistant cannot install add-ons. Run Linky TIC in its own container, with this `docker-compose.yml`:

```yaml
services:
  linky-tic:
    image: ghcr.io/marlboro62/amd64-linky-tic:3.0.3  # 64-bit Raspberry Pi: aarch64-linky-tic
    container_name: linky-tic
    restart: unless-stopped  # required: Linky TIC restarts after a settings change
    ports:
      - "8099:8099"
    volumes:
      - ./linky-tic:/data
```

- Run `docker compose up -d`, then open `http://ADDRESS:8099`: the **Configuration** tab asks where to read the ZLinky. For Home Assistant, enter its address and a long-lived access token (created in your profile).
- The other options in the table below go in `linky-tic/options.json`, for example `{"entite_easf01": "sensor.my_index"}` if your entities have other names; then run `docker compose restart`.
- Update: put the number of the [latest stable version](https://github.com/Marlboro62/linky-tic-addon/releases/latest) in `image`, then run `docker compose up -d` again. The `latest` tag always follows the latest stable version.
- The interface opens without a password until you set one under **Réglages › Accès**. In any case, keep port 8099 on your local network.

---

## Configuration (add-on "Configuration" tab)

| Option | Default | Role |
|---|---|---|
| `entite_*` | `sensor.lixee_…` | ZLinky entities (see requirements). `entite_eait` (production) is optional. |
| `entite_production` | empty | Energy meter (kWh) of your solar panels in Home Assistant. Empty: the panels of the Energy dashboard. |
| `nom_capteur` | empty | Name of the published sensor. If empty: `sensor.tic_linky_<PRM>_consumption`. Keep `linky_<PRM>_` in the name so the card shows the PRM. |
| `nb_jours` | 31 | Number of days in the sensor attributes (7 to 365). |
| `prm` | empty | 14-digit PRM, if the TIC does not give it (Eco-Devices…). Replaces the one from `entite_prm`. |
| `puissance_souscrite_kva` | empty | Overrides the power read from PREF. |
| `publier_capteur` | yes | Publishes the sensor in the card format. |
| `publier_statistiques` | yes | Publishes the Energy dashboard statistics. |
| `url_catalogue` | public repository | Shared offer catalogue, downloaded once a day. Empty: only the catalogue shipped with the add-on. |
| `rte_tempo` | yes | Reads tomorrow's colour from RTE's public open data (no account). |
| `signaux` | yes | **Tempo et réseau** tab: Tempo, EJP, EcoWatt, carbon intensity and Enedis status, read at the source with no account. |
| `rte_ecowatt_cle` | empty | RTE "Ecowatt" API key (free), optional: without it, the forecast comes from monecowatt.fr. |
| `grafana_password` | empty | Enables read-only PostgreSQL access for Grafana. |
| `admin_password` | empty | Enables **read-write** PostgreSQL access (`linky_admin`) for pgAdmin or DBeaver. |
| `option_tarifaire` | `auto` | Meter option: `auto` (read from NGTF), or forced: `TEMPO`, `HC` (off-peak hours), `BASE`. Sets the registers read, the price grid, the applicable offers and entity names. |
| `source` | `ha` | Source of ZLinky values: `ha` (Home Assistant entities) or `mqtt` (read directly from Zigbee2MQTT). |
| `zlinky_mqtt_*` | empty, 1883, `zigbee2mqtt/Lixee` | `mqtt` source: Zigbee2MQTT broker (`zlinky_mqtt_hote`, `_port`, `_utilisateur`, `_mot_de_passe`, `_tls`) and ZLinky topic (`zlinky_mqtt_topic`). |
| `mode_demo` | no | Runs the add-on on one year of **fictitious data**, in a separate database. |
| `debug` | no | Detailed log. |

**Network section** (optional):
- **8100**: direct access to the interface, bypassing Home Assistant with full access even for a non-administrator. An **optional password** can be set under **Réglages › Accès**. Only open it on a trusted local network.
- **5432**: PostgreSQL for Grafana (`grafana_password`, read-only) or pgAdmin and DBeaver (`admin_password`, read-write).

---

## Getting started

1. **Start the add-on.** It imports the Home Assistant history, then follows the meter in real time. The **Réglages › Compteur** tab shows progress.
2. **Choose your offer** in **Contrat › Mon offre** (for example EDF · Tempo · 6 kVA). The add-on applies the prices and subscriptions of each period, then recalculates all costs.
3. **Import the EDF history** (optional, but recommended): in the EDF customer area, "Télécharger mes données" provides a `mes-donnees-elec-….zip` archive. Drop it as is into **Réglages › Données et sauvegardes › Importer l'historique EDF**.
4. **Enter your instalments** in **Par mois › Mensualité et abonnement**. Each line applies from its month, and the adjustment month is entered as €0.
5. **Add the card** to a dashboard:
   ```yaml
   type: custom:content-card-linky-new
   entity: sensor.tic_linky_<PRM>_consumption
   ```
6. **Energy dashboard**: in **Settings › Dashboards › Energy › Add consumption**, add the six `linky_tic:conso_…` statistics, each with its `linky_tic:cout_…` cost.

### Which card should I choose?

With Linky TIC, start with **Carte Enedis Linky New**: it is enough in most cases. The others are optional.

| Your need | Card | Data used |
|---|---|---|
| History, costs, off-peak/peak, Tempo and max power | [Carte Enedis Linky New](https://github.com/Marlboro62/content-card-linky-new) | **Linky TIC** or MyElectricalData new |
| The current day live, and solar buy-back | [Cartes Linky TIC](https://github.com/Marlboro62/linky-tic-cards) | **Linky TIC**, with the MQTT export |
| Following a ZLinky **without** the Linky TIC add-on | [Carte ZLinky](https://github.com/Marlboro62/ZLinky-Card) | ZLinky, directly in Home Assistant |
| Keeping the classic MyElectricalData Linky card | [Carte Enedis Linky V2](https://github.com/Marlboro62/content-card-linky-v2) | MyElectricalData V1 or V2 |
| Power, bill, prices, EcoWatt… one card each | [Cartes Linky Énergie](https://github.com/Marlboro62/linky-energie-cards) | Home Assistant sensors |
| Seeing what each appliance costs | [Carte Linky Appareils](https://github.com/Marlboro62/linky-appareils-card) | Smart plugs and meters |
| Following solar panels day by day | [Carte Linky Solaire](https://github.com/Marlboro62/linky-solaire-card) | Production, import and export sensors |

---

## Prices, bills and taxes

### Offer catalogue

Offers come from the public [linky-tic-offres](https://github.com/Marlboro62/linky-tic-offres) repository, fed by users. It covers about fifteen suppliers and more than 200 dated grids, in 9 offer types: BASE, HC_HP, TEMPO, EJP, SEASONAL, BASE_WEEKEND, HC_WEEKEND, HC_NUIT_WEEKEND and FLEX.

**Suggest an offer with AI mode** (**Offres** tab):
1. Choose the supplier, then click **Mode IA** and copy the prompt into your AI (ChatGPT, Claude, Manus…). The prompt already contains the known offers, so only new ones are retrieved.
2. Paste the answer and click **Vérifier**. The add-on checks the format, price plausibility and differences with the catalogue.
3. **Appliquer chez moi** uses it right away, only for you. **Proposer au catalogue commun** opens a prefilled issue on GitHub. After review, the grids reach everyone.

### Your bill prices

In **Contrat › Saisie manuelle d'une grille**, each grid has a start date and applies until the next one. It contains the six kWh prices, the subscription, or both.
- **Prices incl. VAT**: as on the supplier's price list.
- **Prices excl. VAT, as on the bill**: copy the printed prices (for example "Évolution au 01/02/26 : … à 0,0796 €/kWh"). The add-on adds the excise duty and VAT in force on that date, and the CTA to the subscription.

For several bills, you can also paste the grids at once, in the catalogue format, with **Offres › Mode IA › Appliquer chez moi**, then reapply the offer in **Contrat**.

### Offer comparison

The **Comparatif** tab takes your real consumption over the last 12 months (or the chosen period), half-hour by half-hour. It prices it at the **current rate** of each offer in the catalogue, with the subscription for your power, then ranks the offers from cheapest to most expensive:
- **your offer** (the one applied in **Contrat**, or your entered grid) is highlighted at its rank;
- for each offer, the **difference** with yours is given over the period and **per instalment**, and the dashboard suggests the instalment you would have with the cheapest;
- the type buttons (Base, HC/HP, Tempo…) filter the table.

**Off-peak hours for HC/HP offers** are those of your delivery point. They are **read from your meter**: the distributor register of STGE switches at the off-peak hours set by Enedis, whatever your offer (last 30 days). You can also enter them, for example `22:00-06:00` or `01:30-07:30, 12:30-14:30`. For EJP offers, the comparison uses the **real EJP days** from the EDF calendar (last 12 months). Flex sobriety days and seasonal peak days, unknown for the past, are taken as the Tempo red days: these offers are marked **≈**.

### Bill breakdown

**Par mois** shows the estimated bill breakdown for the chosen period: energy excl. VAT, electricity excise duty, subscription excl. VAT (CTA included) and VAT. Tax rates are dated since 2022, including the 5.5 % VAT on the subscription until 31/07/2025. You can edit them on the same page. The subscription is prorated by day when it changes during a month.

---

## Tempo colours

**Today's colour** is that of the Tempo day, from 6 am to 6 am. It comes from the meter's **STGE** register, otherwise from **LTARF**. For history, it is deduced from the register that increased.

**Tomorrow's colour** is obtained in two ways:
- **RTE** announces it around 10:40 am. The add-on reads it from RTE's public open data (the source of the "Calendrier Tempo" page on services-rte.com) and shows it as "Blanc (annonce RTE)".
- **The meter** only receives it from Enedis **at 8 pm**, and on some days not at all. As soon as it has it, the meter's colour is shown.

The rate of each half-hour is set by the meter register that increases. Off-peak hours therefore follow the meter exactly, including for offers with seasonal time slots.

---

## Grid signals (Tempo et réseau)

Each signal is read directly from its public source, with no account and no other integration:

| Card | Source | Content |
|---|---|---|
| **Tempo** | RTE, open data | Today's and tomorrow's colour, blue, white and red days used and left in the season |
| **EJP** | EDF, particulier.edf.fr site API | Today, tomorrow, days called and left in the season (22 days from 1 November to 31 March), last EJP days. This real calendar is also used in the EJP offer comparison |
| **PP days** | RTE, capacity mechanism PP signals | Today, tomorrow and the day after (PP, non-PP, pending), next expected announcement, days signalled out of 22 (6 of them before 31 December), season dates and announcement rules (D-2 noon, D-1 9:30 am, non-PP the day before at 7 pm; never on weekends, public holidays, 24 and 31 December) |
| **EcoWatt** | RTE | Hourly signal: low-carbon production, no alert, tight system, possible power cuts. Without an account: the D to D+3 forecast read as RTE's **monecowatt.fr** site does, and past days from open data (ODRÉ). When no signal is published for a day, it is "no alert", as on the site (marked "par défaut"). With a free RTE "Ecowatt" API key (`rte_ecowatt_cle` option), the API is used instead |
| **Carbon intensity** | RTE éCO2mix, open data | gCO₂eq/kWh of the French grid every 15 minutes, low-carbon and fossil share, 24-h low and high, hourly curve and CO₂ of your consumption today |
| **Enedis service status** | Enedis DataHub page | The 8 production Data Connect APIs. An Enedis incident does not stop Linky TIC, since it reads the meter |

Data is refreshed every 15 to 60 minutes depending on the source, and the **Actualiser** button refreshes it immediately. If a source does not answer, the card keeps its last data and says so.

## History before the ZLinky (EDF archive)

The "Télécharger mes données" archive from the EDF customer area contains:

| File | Use |
|---|---|
| `mes-puissances-atteintes-30min` | Enedis half-hourly curve, over 2 years: days are rebuilt with TIC precision |
| `mes-index-elec` | Daily Tempo registers, over 3 years: they give each day's colour and cover the days before the curve |
| `ma-puissance-max` | Max power of each day |
| `ma-conso-quotidienne` | Check only (values rounded to the kWh) |

The history joins the first ZLinky readings **seamlessly**; those are never replaced. A new import replaces the previous one. Files never leave the add-on.

### Not an EDF customer: Enedis daily files

On the Enedis website ("Mon compte" › Mes données), download your **daily** data: an Excel `.xlsx` file, or a sheet saved as CSV (one `dd/mm/yyyy;value` line per day), then drop it into **Réglages › Données et sauvegardes › Importer l'historique Enedis**. Values in kWh or Wh, consumption or cumulative registers: everything is recognised.

- **Consumption** is imported for the **base option**. With off-peak hours or Tempo, a daily total cannot be split between off-peak and peak or between colours: use the EDF archive instead, which contains the curve.
- **Injected production** (solar panels) is imported for every option.
- Only daily totals are known: the curve and max power of those days stay empty. The register is rebuilt backwards from the first ZLinky reading (or the EDF import), down to the first missing day in the file.

## Solar production and EDF OA buy-back

If your meter publishes the **injection register** (EAIT, surplus sale), the **☀️ Production** tab appears: energy injected per day (midnight to midnight), per month and per **contract year** (from one anniversary date to the next), with the **income** from the buy-back contract. An OA contract tariff is revised every year: enter the commissioning date and one line per tariff with its effective date; each day is paid at the tariff in force that day.

With the `ha` source, set the injection register entity in the `entite_eait` option; with Zigbee2MQTT, it is read automatically. The MQTT export then adds production (today, yesterday, month, contract year), income and the **buy-back tariff**, usable as the return price in the Home Assistant Energy dashboard.

### Self-consumption

The Linky cannot see the solar energy you use directly. To work it out, Linky TIC reads your panels' production in Home Assistant: those in the **Energy** dashboard are used automatically; otherwise enter their energy meter (kWh) in the `entite_production` option (several meters: comma-separated). Export remains the Linky injection register, `entite_eait`.

The Production page then shows, per day, per month and for the year: production, export, **self-consumed** energy, **self-consumption rate**, **share of your needs** covered by the sun and **savings** at your tariff at the time of use. History comes from Home Assistant statistics, up to two years. A connection to Home Assistant is required. With a battery, stored energy counts as self-consumed.

---

## Exports

### InfluxDB and VictoriaMetrics (Exports tab)

Measurements use the InfluxDB line protocol, which VictoriaMetrics accepts on `/write`:

| Measurement | Content |
|---|---|
| `linky_tic_jour` | One point per day, at midnight Paris time: kWh, off-peak/peak, costs, max power (tags `prm`, `couleur`) |
| `linky_tic_heure` | One point per hour, colour and rate: `kwh`, `cout` |
| `linky_tic_courbe` | One point per half-hour: `puissance_w`, `kwh`, `cout` (tags `tarif`, `couleur`) |

Settings to fill in:
- **InfluxDB 1.8**: URL, database, user and password.
- **InfluxDB 2.x**: URL, organisation, bucket and token.
- **VictoriaMetrics**: URL (for example `http://victoria-metrics:8428`), plus user and password if needed.

The first send transmits the whole history. After that, the last 3 days are resent on each pass, at least every 15 minutes. The **Tester la connexion** and **Exporter maintenant** buttons check the configuration.

### Sensors without MQTT

The **Capteurs Home Assistant** card (Exports tab) creates about sixty sensors, even without a broker: **MQTT**, **Direct** (written by the add-on, nothing to install) or **YAML** (text to paste into `configuration.yaml`). None is added by default. Details in the [documentation](linky_tic/DOCS.md) (in French).

### MQTT

In the **MQTT** card of the **Réglages › Exports** tab, all add-on data is published as JSON to a broker, as retained messages, under `<prefix>/<PRM>/` (default `linky_tic/<PRM>/`):

| Topic | Content |
|---|---|
| `etat` | Online, version, publication time |
| `instantane` | Power, current rate and colours, meter registers, today's max power |
| `consommation/aujourdhui`, `hier`, `semaine`, `mois`, `annee` | kWh, off-peak/peak, cost, max power |
| `consommation/7_jours` | The last 7 days |
| `mensuel` | Current month vs. instalment |
| `reseau/tempo`, `ejp`, `pp`, `ecowatt`, `carbone`, `enedis` | Grid signals |
| `comparatif` | Your offer, its rank and the 5 cheapest offers |
| `prix` | Current Tempo grid (`BLEU`, `BLANC`, `ROUGE` × `HC`, `HP`, in €/kWh incl. VAT) and monthly subscription, from the offer chosen in **Contrat** |

Settings:
- **Home Assistant broker (Mosquitto)**: ticked by default, host, port and credentials come from the Supervisor. Untick it for another broker (host, port, user, password, TLS).
- **Prefix**, **QoS**, **retain** and **publication frequency** (5 minutes by default).

The **Tester la connexion** and **Publier maintenant** buttons check sending. The **Messages MQTT** card reads the broker back and shows messages by category.

#### Home Assistant discovery

Ticked by default, the **Découverte Home Assistant** box also publishes MQTT discovery messages: Home Assistant creates the **"Linky TIC"** device, with about sixty entities (power and load rate, today's and tomorrow's Tempo colours, registers, consumption and cost per day, week, month and year, estimated bill of the month, instalment balance and estimated adjustment, subscribed power advice, Tempo, EJP and PP days left, EcoWatt, carbon intensity, Enedis API status, your offer's rank and possible saving, TIC online, version). With Tempo, registers are named by colour and rate ("Index HC Bleu"…); otherwise EASF01 to EASF06, disabled by default. The injection register (EAIT) only appears if the meter has one.

The **current kWh price** entity (€/kWh incl. VAT, current colour and hour, from your grid) can be chosen in the Energy dashboard as the "entity with current price": Home Assistant then also prices the consumption of every tracked device (smart plugs…). Discovery configurations are only resent when they change, and at least once an hour.

The balance and adjustment follow the **period start** set in the **Consommation** tab (the day of your annual bill).

- Configurations are published under `<discovery prefix>/<component>/linky_tic_<PRM>/<entity>/config` (prefix `homeassistant` by default), always as retained messages.
- Unticking the box clears these configurations at the next publication: the device disappears from Home Assistant.
- Keep **retain** ticked: otherwise entities stay "unknown" after a Home Assistant restart, until the next publication.

With an **external broker** relayed to Home Assistant by a Mosquitto bridge (`bridge.conf`), let both topic families in (the MQTT card shows these lines with your PRM):

```conf
topic linky_tic/<PRM>/# in 0
topic homeassistant/+/linky_tic_<PRM>/+/config in 0
```

### Grafana

To connect directly to the database:
1. Set the `grafana_password` option.
2. Open port **5432** in the Network section.
3. In Grafana, add a **PostgreSQL** data source with host `<Home Assistant IP>:5432`, database `linky_tic`, user `grafana_ro` and that password, without SSL.

Access is read-only, on all data tables (`jour`, `conso_horaire`, `courbe_30min`, `releve`, `grille_prix`, `mensualite`, `taux_taxes`…). It is limited to the local network.

**Ready-to-import dashboard**: [`grafana/linky-tic.json`](grafana/linky-tic.json) (*Dashboards › New › Import*, then choose the PostgreSQL source). It shows consumption and cost for the period, the off-peak share, daily off-peak/peak consumption, days per colour and the Tempo calendar, monthly cost, daily max power and the half-hourly load curve.

### JC144's offer comparator

The **Courbe 30 min** tab exports a `conso-courbe-30min_<PRM>_<start>-<end>.csv` file in the format expected by [JC144's comparator](https://github.com/JC144/EDF_Simulateur_Prix). Only complete days are exported. Do not rename the file.

---

## Data and backups

- The **PostgreSQL 17** database lives in `/data/postgres`. It is never purged, survives updates and is part of Home Assistant backups.
- The add-on backup is taken **hot**, without stopping it: just before, the database is copied by `pg_dump` (consistent copy) into `/data/sauvegarde_ha`; PostgreSQL files, which change during the copy, are not backed up. After a restore, the add-on rebuilds the database from that copy at startup.
- **Watchdog**: the Supervisor polls `/api/sante` (interface and database) and restarts the add-on if it stops answering.
- **TIC online**: the **Réglages › Compteur** tab and the "TIC en ligne" MQTT entity report a silent ZLinky (no value for 15 minutes, or ZLinky unavailable in Home Assistant).
- After a stop, missed readings are caught up from the Home Assistant history, within its retention (10 days by default). Beyond that, the hourly register statistics keep correct days, but not the half-hourly curve.

---

## Fixing the database

In the **Réglages › Données et sauvegardes** tab, "Corriger la base" card. Each fix is targeted, logged, then followed by a recalculation of the affected days:
- **Tempo colour of a day**: it is forced, takes priority over the meter's, and can be removed to return to the recorded colour.
- **Readings of a period**: show the readings of a value (register, power, curve, STGE…) between two moments, then delete the outliers. Days are recalculated by interpolating between the remaining readings.
- **Recalculation** of a chosen period.

**Full access**: with the `admin_password` option and port 5432, connect **pgAdmin** or **DBeaver** to `<Home Assistant IP>:5432`, with database `linky_tic`, user `linky_admin` and that password. Access is read-write on all tables, local network only. A mistake can damage the data: download the database first.

## Backing up the database

- **Home Assistant backups**: the database is already included. Home Assistant can send them to **Google Drive**, **OneDrive**, **Home Assistant Cloud** or a **NAS (Synology…) over SMB or NFS**, in *Settings › System › Backups*.
- **Download the database** (**Réglages › Données et sauvegardes** tab): a `linky_tic_YYYYMMDD-HHMM.sql.gz` file (compressed SQL `pg_dump` export), to keep on a PC. It is readable and restorable anywhere, even without Home Assistant.
- **Restore**: drop that file into the same card. The restore is all or nothing: on error, the database stays intact. The current database is first copied to `/data/sauvegardes/avant_restauration.sql.gz`.
- **Automatic backups**: up to 20 destinations, each with its own frequency and number of copies (24 h and 7 copies by default). The database is sent to all of them at the same time, and one failing does not affect the others. The connection is direct, with nothing to set up in Home Assistant:
  - **CIFS / SMB** (Synology, OpenMediaVault, Windows…): `\\192.168.1.22\Share\linky_tic`, with a user and password.
  - **NFS**: `192.168.1.22:/volume1/Share/linky_tic`. The server must allow Home Assistant's IP address to read and write.
  - **Disk or folder**: a USB disk or an already mounted share, for example `/share/USB/linky_tic`.
  - **Automatic upload over WebDAV**: to a **Synology** (*WebDAV Server* package, HTTPS port 5006), **Nextcloud** (`https://…/remote.php/dav/files/<user>/<folder>/`), ownCloud, Box or pCloud. You set the frequency (24 h by default) and the number of copies kept (7 by default, the oldest are deleted). The **Tester** and **Envoyer maintenant** buttons are in the same card. A box lets you accept a self-signed certificate.

---

## Known limitations

- The STGE register must be published in hexadecimal, for example `833AD401`.
- On the ZLinky, STGE, LTARF, NGTF, SMAXSN-1, PREF and DATE are not sent spontaneously (read-only attributes). Registers, SMAXSN, SINSTS and CCASN are. Max power therefore comes from SMAXSN, and a value republished when the ZLinky comes back (after "unavailable") does not set the Tempo colour.
- The **Tempo**, **off-peak hours (HC/HP)** and **base** options are supported (0.8.0). The meter's EJP, weekend or seasonal options are not yet: choose the closest option in `option_tarifaire`.
- Outside Tempo, the EDF file import takes the half-hourly curve, with the off-peak hours of your contract (to be checked before importing), but not the daily registers of the file.

---

## Development

### Architecture

```
ZLinky ──► Zigbee2MQTT or ZHA ──► HA entities ──► WebSocket API (state, history, statistics)
                                                         │
                   RTE open data (tomorrow's colour) ────┤
                   linky-tic-offres catalogue ───────────┤
                                                         ▼
                              Linky TIC add-on (Python 3.12, aiohttp, asyncpg)
                              ├─ raw readings ───────────► PostgreSQL 17 (/data, never purged)
                              ├─ calculation: half-hours → hours → days, colours, costs, max power
                              ├─ sensor ─────────────────► POST /api/states
                              ├─ Energy statistics ──────► recorder/import_statistics
                              ├─ exports ────────────────► InfluxDB, VictoriaMetrics
                              └─ interface (ingress 8099, direct 8100)
```

| File (`linky_tic/app/linky_tic/`) | Role |
|---|---|
| `stge.py`, `tarifs.py` | STGE and LTARF decoding, Tempo day, tomorrow's colour |
| `decoupage.py`, `moteur.py` | Readings → half-hours, hours, days; colours, costs, max power |
| `format_carte.py` | Sensor attributes in the card format |
| `historique.py`, `ha.py` | Home Assistant client, reading history and statistics |
| `source_mqtt.py` | Reads the ZLinky directly from Zigbee2MQTT (option `source: mqtt`), without Home Assistant |
| `config.py`, `configuration.py` | Add-on options; setup assistant outside Home Assistant OS (LXC container…) |
| `service.py` | Import, real time, periodic calculation, publication, exports, RTE |
| `rte.py` | Tempo colours from RTE open data |
| `mensuel.py`, `facturation.py` | Monthly summary, instalments, bill breakdown, excl. VAT → incl. VAT conversion |
| `offres.py`, `catalogue_offres.py` | Offer catalogue, contribution, checking |
| `prix.py` | Dated price grids: price in force each day |
| `import_edf.py` | Reading the EDF archive and rebuilding registers |
| `import_enedis.py` | Reading Enedis daily files (.xlsx, .csv) |
| `logement.py` | Estimated energy label of the home (French DPE scale) |
| `production.py` | Daily injected production and buy-back contract income (EDF OA) |
| `mqtt_export.py` | MQTT export: topics, publication, reading retained messages |
| `exports.py`, `jc144.py` | Line protocol (InfluxDB, VictoriaMetrics), CSV for JC144 |
| `signaux.py` | Tempo (season), EJP (EDF), EcoWatt, carbon intensity (éCO2mix), Enedis service status |
| `puissance.py` | Subscribed power: days close to the limit, advice (keep, lower or raise one step) |
| `notifications.py` | Home Assistant notifications, each alert sent only once |
| `comparatif.py` | Comparison: consumption split, prices per offer type, ranking and differences |
| `sauvegarde.py` | Export (`pg_dump`), restore (`psql`), WebDAV upload with rotation |
| `demo.py` | Demo mode: fictitious Tempo calendar and curve, simulated Home Assistant client, PC demo |
| `db.py`, `migrations/` | PostgreSQL database and migrations |
| `web.py`, `web/` | JSON API and interface (HTML, JS and CSS with no dependencies) |

### Tests

```powershell
cd linky_tic\app
py -3.12 -m venv ..\..\.venv
..\..\.venv\Scripts\python -m pip install -e ".[dev]"
..\..\.venv\Scripts\python -m pytest -q
```

- **Logic covered**: STGE, splitting (clock changes included), costs with dated grids, sensor format, history, instalments, billing, catalogue, exports, JC144 CSV, EDF import, price entry, tomorrow's colour, demo mode, corrections, export and restore (real PostgreSQL), WebDAV upload (fake server).
- **Real data**: real ZLinky registers from November and December 2026, compared with Enedis data, with less than 0.2 kWh and 5 cents difference per day.
- **Real database**: `test_base_postgres.py` starts a portable PostgreSQL (`pgserver`), or uses `LINKY_TIC_TEST_DSN`.

CI (`.github/workflows/build.yml`) runs the tests, then builds the image for amd64 and aarch64. On `main`, it publishes the images of a new `config.yaml` version to ghcr.io (`ghcr.io/marlboro62/amd64-linky-tic` and `aarch64-linky-tic`); a version already published is never overwritten. It also tests the AppArmor profile (`linky_tic/apparmor.txt`): the hot backup test is replayed with the container confined, and any denial fails the CI.

### Online demo

The GitHub Pages demo (`demo/`) is a snapshot of the local demo: [`.github/scripts/demo_en_ligne.py`](.github/scripts/demo_en_ligne.py) collects the requests made by the interface from the demo log, saves each response in `demo/donnees/` and copies the interface with [`demo-en-ligne.js`](.github/scripts/demo-en-ligne.js), which freezes the clock and serves those responses. To regenerate it:

```powershell
cd linky_tic\app
$env:LINKY_TIC_DEMO_SOLAIRE = "1"   # with the fictitious solar production
..\..\.venv\Scripts\python -m linky_tic.demo > demo.log 2>&1   # in another terminal, left open
cd ..\..
.venv\Scripts\python .github\scripts\demo_en_ligne.py --journal linky_tic\app\demo.log --onglets
```

### Versions

Current stable version: [the latest release](https://github.com/Marlboro62/linky-tic-addon/releases/latest). The number is the same in `config.yaml`, `__init__.py`, `pyproject.toml` (PEP 440 form) and `CHANGELOG.md`. Details of each version, betas included, are in [linky_tic/CHANGELOG.md](linky_tic/CHANGELOG.en.md).

---

## Support and license

Feedback and suggestions are welcome in the [issues](https://github.com/Marlboro62/linky-tic-addon/issues). If the add-on helps you, a [coffee](https://www.buymeacoffee.com/Marlboro62) or a [Ko-fi](https://ko-fi.com/M4M2QL45X) is always appreciated.

License: proprietary, all rights reserved. Personal, non-commercial use is allowed; any other use (modification, redistribution, reuse of the code, commercial use) requires the author's written permission. Details and history in [LICENSE](LICENSE). Linky TIC is not affiliated with Enedis, RTE, EDF or LiXee.
