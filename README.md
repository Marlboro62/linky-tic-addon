<p align="center">
  🇫🇷 <strong>Français</strong> · 🇬🇧 <a href="README.en.md">English</a> · 🇩🇪 <a href="README.de.md">Deutsch</a> · 🇪🇸 <a href="README.es.md">Español</a> · 🇷🇺 <a href="README.ru.md">Русский</a> · 🇸🇦 <a href="README.ar.md">العربية</a>
</p>

<p>
  ☕ <strong>Si cet add-on vous est utile, vous pouvez soutenir le projet :</strong>
</p>

<div style="white-space: nowrap; line-height: 0;">
  <a
    href="https://www.buymeacoffee.com/Marlboro62"
    target="_blank"
    rel="noopener noreferrer"
    style="display: inline-block; text-decoration: none; vertical-align: middle;"
  ><img
    src="https://img.buymeacoffee.com/button-api/?text=Offrir%20un%20caf%C3%A9&emoji=%E2%98%95&slug=Marlboro62&button_colour=FF5F5F&font_colour=ffffff&font_family=Cookie&outline_colour=000000&coffee_colour=FFDD00"
    alt="Offrir un café sur Buy Me a Coffee"
    height="45"
    style="display: block; border: 0;"
  ></a>&nbsp;&nbsp;<a
    href="https://ko-fi.com/M4M2QL45X"
    target="_blank"
    rel="noopener noreferrer"
    style="display: inline-block; text-decoration: none; vertical-align: middle;"
  ><img
    src="https://storage.ko-fi.com/cdn/kofi6.png?v=6"
    alt="Soutenir le projet sur Ko-fi"
    height="45"
    style="display: block; border: 0;"
  ></a>
</div>

<p align="center"><img src="linky_tic/logo.png" alt="Linky TIC" width="250"></p>

# Linky TIC

[![Version](https://img.shields.io/github/v/release/Marlboro62/linky-tic-addon?label=version&color=41BDF5)](linky_tic/CHANGELOG.md)
[![Licence](https://img.shields.io/badge/licence-usage%20personnel-lightgrey.svg)](LICENSE)
[![CI](https://img.shields.io/github/actions/workflow/status/Marlboro62/linky-tic-addon/build.yml?branch=main&label=CI)](https://github.com/Marlboro62/linky-tic-addon/actions/workflows/build.yml)
[![Home Assistant OS](https://img.shields.io/badge/Home%20Assistant-add--on-41BDF5.svg)](https://www.home-assistant.io/addons/)
![Architectures](https://img.shields.io/badge/arch-amd64%20%7C%20aarch64-blue.svg)
[![Activité des commits](https://img.shields.io/github/commit-activity/y/Marlboro62/linky-tic-addon)](https://github.com/Marlboro62/linky-tic-addon/commits/main)
[![Démo en ligne](https://img.shields.io/badge/d%C3%A9mo-en%20ligne-4ade80.svg)](https://marlboro62.github.io/linky-tic-addon/demo/)

Add-on Home Assistant qui suit **votre consommation électrique Tempo à partir de la seule TIC du Linky**, lue par un **LiXee ZLinky**. Il donne la consommation par jour, les heures creuses et pleines par couleur, les coûts, la puissance maximale, la courbe à la demi-heure, le suivi des mensualités et le détail estimé de la facture.

[![Ajouter le dépôt à Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FMarlboro62%2Flinky-tic-addon)

---

## Aperçu

### 🌐 [Essayer la démo en ligne](https://marlboro62.github.io/linky-tic-addon/demo/)

L'interface complète, dans votre navigateur, sans rien installer : un an de **données fictives** (PRM `00000000000000`), tous les onglets, figés au moment de la capture. Les actions (enregistrer, importer, publier…) y sont désactivées.

Captures du **mode démo** (données fictives, PRM `00000000000000`) : vous pouvez lancer la même démo dans l'add-on ou sur un PC, voir [Mode démo](#mode-démo).

| Tableau de bord | Consommation |
|---|---|
| ![Tableau de bord](docs/captures/accueil.png) | ![Consommation](docs/captures/conso.png) |
| **Par mois et mensualité** | **Comparatif des offres** |
| ![Par mois](docs/captures/mois.png) | ![Comparatif](docs/captures/comparatif.png) |
| **Réseau : Tempo, EJP, PP, EcoWatt, carbone** | **Puissance souscrite** |
| ![Réseau](docs/captures/reseau.png) | ![Puissance](docs/captures/puissance.png) |
| **Courbe 30 min** | **Imports, corrections, sauvegardes** |
| ![Courbe 30 min](docs/captures/courbe.png) | ![Imports, corrections, sauvegardes](docs/captures/etat.png) |
| **Jours** | **Production solaire et rachat** |
| ![Jours](docs/captures/jours.png) | ![Production solaire et rachat](docs/captures/production.png) |
| **Contrat et grilles de prix** | **Catalogue des offres** |
| ![Contrat et grilles de prix](docs/captures/prix.png) | ![Catalogue des offres](docs/captures/offres.png) |
| **Exports : InfluxDB, VictoriaMetrics, MQTT** | **Consommation par appareil** |
| ![Exports : InfluxDB, VictoriaMetrics, MQTT](docs/captures/exports.png) | ![Consommation par appareil](docs/captures/appareils.png) |
| **Étiquette énergie estimée** | |
| ![Étiquette énergie estimée](docs/captures/etiquette.png) | |

---

## Pourquoi Linky TIC

| | Linky TIC | Service en ligne (API Enedis) |
|---|---|---|
| Source | Le compteur lui-même, par la TIC | Données Enedis, à J+1 |
| Délai | Temps réel | Le lendemain |
| Compte, consentement, quota | Aucun | Compte, consentement Enedis, quotas |
| HC/HP par couleur | Index réels du compteur (EASF01 à 06) | Souvent simulés à partir de la courbe |
| Couleur Tempo | Registre STGE du compteur, sinon open data RTE | Service tiers |
| Historique | Base PostgreSQL locale, jamais purgée | Dépend du service |
| Dépendances | Aucune autre intégration | Passerelle, compte, jeton |

En bref :
- **Tout reste chez vous** : les relevés et les calculs restent dans une base PostgreSQL embarquée, qui fait partie des sauvegardes de Home Assistant.
- **Exact au kWh près** : sur une année de facture EDF Tempo, l'écart est de 2 kWh sur 4 067 kWh et de 1,68 € sur 861 € TTC.
- **Historique complet** : l'archive « Télécharger mes données » d'EDF couvre les jours d'avant le ZLinky, jusqu'à 3 ans en arrière.
- **Compatible** : le capteur publié suit le format attendu par la carte [content-card-linky-new](https://github.com/Marlboro62/content-card-linky-new), et l'add-on alimente le tableau de bord Énergie de Home Assistant.

---

## Fonctionnalités

### Interface (panneau « Linky TIC » de la barre latérale)

| Page | Contenu |
|---|---|
| **Accueil** | Hier, la semaine, le mois et l'année, la puissance max d'hier et les 30 derniers jours par couleur et par tarif |
| **Consommation › Années, Mois** | Totaux **par année civile** et, en dessous, **par période de contrat** (repartant chaque année à la date du contrat, par exemple le 13/10), en kWh ou en €, avec : évolution par rapport à N-1, répartition HC/HP et par couleur, comparaisons mensuelles, HC/HP sur 12 mois et pics de puissance |
| **Consommation › Jours** | Détail par jour, par couleur et par tarif, exportable en CSV |
| **Consommation › Courbe 30 min** | Courbe de charge du Linky (CCASN), avec un export pour le **comparateur d'offres de JC144** |
| **Consommation › Appareils** | kWh et coût de **chaque appareil** du tableau de bord Énergie de Home Assistant, par contrat, par année civile ou sur une période libre, avec le détail HC/HP et par couleur Tempo. Facultative : option `page_appareils` |
| **☀️ Production** | Avec des panneaux solaires : **autoconsommation** (production, export, taux, économie) ; production par jour, mois et **année de contrat**, et **revenu du rachat EDF OA** d'après vos tarifs datés |
| **Budget › Bilan mensuel** | Bilan de chaque mois comparé à la **mensualité prélevée** (statut Économie, Normal ou Dépassement, solde cumulé, régularisation estimée) et **détail estimé de la facture** (énergie HT, accise, abonnement, TVA) |
| **Budget › Mon offre** | Choix du fournisseur, de l'offre et de la puissance dans le catalogue, avec tout l'historique des prix et des abonnements, ou saisie manuelle des prix d'une facture (TTC ou HT) |
| **Budget › Comparer** | Votre consommation réelle chiffrée au prix actuel de **chaque offre du catalogue** (Base, HC/HP, Tempo, EJP, week-end, saisonnières, Flex), abonnement compris, puis classée de la moins chère à la plus chère. **Votre offre est située dans le classement**, avec l'écart sur la période et **par mensualité** |
| **Budget › Catalogue** | Catalogue collectif des offres, et **mode IA** pour en proposer de nouvelles |
| **Tempo et réseau** | **Tempo** (aujourd'hui, demain, jours restants de la saison), **EJP** (calendrier EDF, jours tirés et restants), **jours PP** (périodes de pointe RTE), **EcoWatt** heure par heure, **intensité carbone** du réseau (éCO2mix, part fossile, plus bas et plus haut sur 24 h, CO₂ de la maison) et **état des services Enedis** |
| **Logement › Étiquette énergie** | Note estimée de A à G d'après votre consommation réelle, votre surface, votre chauffage (électrique, bois, gaz, fioul…) et votre eau chaude. **Ce n'est pas un DPE** |
| **Logement › Puissance** | Puissance max de chaque jour et son heure, comparée à la puissance souscrite |
| **Réglages › Exports** | Envoi vers **InfluxDB** (1.8 et 2.x), **VictoriaMetrics** et un **broker MQTT** (toutes les informations en JSON), avec un lecteur des messages publiés |
| **Réglages › Compteur, Données et sauvegardes** | Compteur, base, **import de l'historique EDF ou Enedis**, **corrections** de la base, **export, restauration et envoi automatique** de la base, capteur publié, journal |
| **Réglages › Aide et contact** | Signaler un problème, proposer une idée, contacter l'auteur ou soutenir le projet |

L'en-tête affiche la couleur du jour et celle du lendemain, un éventuel jour rouge annoncé, l'état de la TIC, le tarif en cours et la charge par rapport à la puissance souscrite. Les pages sont rangées en menus, **en haut ou à gauche** au choix. Un bouton en haut à droite règle le thème : automatique (suit Home Assistant), sombre ou clair.

### Dans Home Assistant

- **Capteur** `sensor.tic_linky_<PRM>_consumption`, au format attendu par la carte `content-card-linky-new` : consommation par jour, HC/HP, coûts, puissance max, courbe 30 min et couleurs Tempo.
- **Notifications** (Réglages › Alertes) : jour Tempo rouge ou blanc demain, jour rouge annoncé deux jours avant, jour PP ou EJP demain, EcoWatt orange ou rouge, mensualité dépassée, puissance proche de la limite (maximum du jour au-delà d'un seuil réglable), ZLinky muet. Chaque alerte n'est envoyée qu'une fois, en notification persistante ou vers l'application mobile (`notify.mobile_app_…`).
- **Fin de saison Tempo** (menu Tempo et réseau) : part des jours ouvrés à venir qui seront rouges d'ici le 31 mars (et des jours possibles en blanc), d'après les jours restants.
- **Puissance souscrite** (Logement › Puissance) : maximum sur un an, jours au-dessus de 90 % et de 100 %, conseil (garder, baisser ou monter d'un cran) et écart d'abonnement annuel de votre offre.
- **Tableau de bord Énergie** : statistiques externes `linky_tic:conso_<couleur>_<hc|hp>` (kWh) et `linky_tic:cout_<couleur>_<hc|hp>` (€). Elles donnent six sources de consommation, avec leur coût.

---

## Mode démo

Pour essayer ou montrer Linky TIC sans ZLinky, sur **un an de données fictives** : un calendrier Tempo crédible (22 jours rouges, 43 blancs), un foyer de 9 kVA chauffé à l'électricité, l'offre EDF Tempo du catalogue et des mensualités. Un bandeau rappelle que tout est fictif, avec le PRM `00000000000000`.

- **En ligne** : [marlboro62.github.io/linky-tic-addon/demo](https://marlboro62.github.io/linky-tic-addon/demo/), sans rien installer (instantané figé, actions désactivées).
- **Dans l'add-on** : cochez l'option `mode_demo` et redémarrez. Les données vont dans une base séparée (`linky_tic_demo`) : votre vraie base n'est pas touchée, et rien n'est lu ni écrit dans Home Assistant. Décochez l'option pour retrouver vos données.
- **Sur un PC** (Python 3.12), depuis le dépôt :
  ```powershell
  cd linky_tic\app
  py -3.12 -m venv ..\..\.venv
  ..\..\.venv\Scripts\python -m pip install -e ".[dev]"
  ..\..\.venv\Scripts\python -m linky_tic.demo
  ```
  Ouvrez ensuite http://localhost:8099. Un PostgreSQL portable (`pgserver`) démarre dans un dossier temporaire, supprimé à l'arrêt (Ctrl+C). Il faut moins d'une minute pour générer l'année de données. Pour utiliser votre propre PostgreSQL : `LINKY_TIC_DEMO_DSN=postgresql://…`. Pour changer le port : `PORT_WEB`. Pour ajouter des panneaux solaires fictifs (onglet Production) : `LINKY_TIC_DEMO_SOLAIRE=1`.

---

## Prérequis

- Un Linky en **mode TIC standard**, et un **LiXee ZLinky** appairé dans **Zigbee2MQTT** ou **ZHA**.
- Les entités du ZLinky **activées** dans Home Assistant (certaines sont désactivées par défaut) :

  | Grandeur TIC | Rôle | Entité par défaut (Zigbee2MQTT, appareil nommé `lixee`) |
  |---|---|---|
  | EASF01 à EASF06 | Index Bleu HC, Bleu HP, Blanc HC, Blanc HP, Rouge HC, Rouge HP | `sensor.lixee_easf01` … `sensor.lixee_easf06` |
  | EAST | Index total | `sensor.lixee_east` |
  | LTARF, NGTF | Tarif en cours, nom du calendrier | `sensor.lixee_current_price`, `sensor.lixee_current_tarif` |
  | STGE | Registre de statuts (couleur du jour et du lendemain) | `sensor.lixee_status_register` |
  | SMAXSN, SMAXSN-1 | Puissance max du jour et de la veille | `sensor.lixee_smaxsn`, `sensor.lixee_smaxsn_1` |
  | SINSTS, CCASN | Puissance instantanée, courbe de charge | `sensor.lixee_sinsts`, `sensor.lixee_ccasn` |
  | PREF, PRM | Puissance souscrite, numéro de PRM | `sensor.lixee_pref`, `sensor.lixee_site_id` |

  Sous ZHA, ou si votre appareil porte un autre nom, indiquez vos entités dans les options.
- Le **recorder** de Home Assistant, actif par défaut : l'historique déjà enregistré est importé au premier démarrage.

---

## Installation

1. Ajoutez le dépôt à Home Assistant, en un clic :

   [![Ajouter le dépôt à Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FMarlboro62%2Flinky-tic-addon)

   ou à la main : **Paramètres › Modules complémentaires › Boutique › ⋮ › Dépôts**, puis ajoutez :
   ```
   https://github.com/Marlboro62/linky-tic-addon
   ```
2. Installez **Linky TIC**. Home Assistant télécharge l'image prête à l'emploi depuis ghcr.io, sans rien construire (Home Assistant OS ou Supervised, sur amd64 ou aarch64).
3. Vérifiez les options (voir ci-dessous), puis démarrez l'add-on et activez **Afficher dans la barre latérale**.

**Mises à jour** : **Boutique › ⋮ › Rechercher des mises à jour**, puis installez la nouvelle version.

**Essayer les bêtas** (facultatif) : ajoutez le dépôt `https://github.com/Marlboro62/linky-tic-addon#beta` dans la boutique. « Linky TIC (bêta) » s'installe **à côté** de la version stable, avec sa propre base et ses propres réglages. Pour ne pas écrire en double, elle ne publie ni le capteur de la carte ni les statistiques Énergie, sauf si vous activez ces options.

**Zigbee2MQTT sur un autre serveur** : avec l'option `source: mqtt`, Linky TIC lit le ZLinky **directement dans le topic de Zigbee2MQTT** (par défaut `zigbee2mqtt/Lixee`), avec le broker et les identifiants des options `zlinky_mqtt_*`. Home Assistant reste utilisé pour le capteur, les statistiques Énergie et les notifications.

**Proxmox (LXC)** : installez Linky TIC dans un conteneur, en une commande et sans question, avec [linky-tic-proxmox](https://github.com/Marlboro62/linky-tic-proxmox). À la première ouverture de l'interface, l'onglet **Configuration** demande où lire le ZLinky (Zigbee2MQTT ou Home Assistant) ; Home Assistant y est facultatif.

**Synology (DSM)** : Linky TIC s'installe comme un paquet sur un NAS Synology. Téléchargez le fichier `.spk` qui correspond à votre NAS sur la [page de la version 3.0.2](https://github.com/Marlboro62/linky-tic-addon/releases/tag/v3.0.2) :

| Votre NAS | DSM | Fichier à prendre | À installer avant |
|---|---|---|---|
| Processeur Intel ou AMD 64 bits | 7.0 et 7.1 | `…_dsm7.0-7.1_x86_64.spk` | **Docker** (Centre de paquets) |
| Processeur ARM 64 bits Realtek ou Marvell, sans Docker | 7.2 et plus | `…_sans-docker_dsm7.2+_arm64.spk` | **Python 3.12**, de la source [SynoCommunity](https://packages.synocommunity.com/) |
| Processeur Intel ou AMD 64 bits | 7.2 et plus | Pas de paquet : utilisez le `docker-compose.yml` ci-dessous dans **Container Manager › Projet** (non testé) | **Container Manager** |

- Dans le **Centre de paquets**, cliquez sur **Installation manuelle** et choisissez le fichier. DSM prévient que le paquet ne vient pas de Synology : c'est normal.
- Ouvrez Linky TIC depuis le menu de DSM, ou sur `http://ADRESSE_DU_NAS:8099` : l'onglet **Configuration** demande où lire le ZLinky. Home Assistant y est facultatif.
- Mise à jour : installez le nouveau fichier `.spk` de la même façon ; les données et les réglages sont gardés. Avant de désinstaller, téléchargez la base (**Réglages › Données et sauvegardes › Sauvegarder la base**).
- Sans Docker, l'envoi des sauvegardes vers un partage **NFS** n'est pas disponible.
- Essayé avec DSM 7.1.1 (avec Docker) et DSM 7.4 (sans Docker).

**Docker (Home Assistant Container)** : sans Supervisor, Home Assistant ne peut pas installer d'add-on. Lancez Linky TIC dans son propre conteneur, avec ce `docker-compose.yml` :

```yaml
services:
  linky-tic:
    image: ghcr.io/marlboro62/amd64-linky-tic:3.0.3  # Raspberry Pi 64 bits : aarch64-linky-tic
    container_name: linky-tic
    restart: unless-stopped  # nécessaire : Linky TIC redémarre après un changement de réglages
    ports:
      - "8099:8099"
    volumes:
      - ./linky-tic:/data
```

- Lancez `docker compose up -d`, puis ouvrez `http://ADRESSE:8099` : l'onglet **Configuration** demande où lire le ZLinky. Pour Home Assistant, indiquez son adresse et un jeton d'accès longue durée (à créer dans votre profil).
- Les autres options du tableau ci-dessous s'écrivent dans `linky-tic/options.json`, par exemple `{"entite_easf01": "sensor.mon_index"}` si vos entités portent d'autres noms ; relancez ensuite avec `docker compose restart`.
- Mise à jour : mettez le numéro de la [dernière version stable](https://github.com/Marlboro62/linky-tic-addon/releases/latest) dans `image`, puis relancez `docker compose up -d`. L'étiquette `latest` suit toujours la dernière version stable.
- L'interface s'ouvre sans mot de passe tant que vous n'en choisissez pas un dans **Réglages › Accès**. Dans tous les cas, gardez le port 8099 sur votre réseau local.

---

## Configuration (onglet « Configuration » de l'add-on)

| Option | Par défaut | Rôle |
|---|---|---|
| `entite_*` | `sensor.lixee_…` | Entités du ZLinky (voir les prérequis). `entite_eait` (production) est facultative. |
| `entite_production` | vide | Compteur d'énergie (kWh) de vos panneaux solaires dans Home Assistant. Vide : les panneaux du tableau de bord Énergie. |
| `nom_capteur` | vide | Nom du capteur publié. S'il est vide : `sensor.tic_linky_<PRM>_consumption`. Gardez `linky_<PRM>_` dans le nom pour que la carte affiche le PRM. |
| `nb_jours` | 31 | Nombre de jours dans les attributs du capteur (de 7 à 365). |
| `prm` | vide | PRM à 14 chiffres, si la TIC ne le donne pas (Eco-Devices…). Remplace celui de `entite_prm`. |
| `puissance_souscrite_kva` | vide | Remplace la puissance lue dans PREF. |
| `publier_capteur` | oui | Publie le capteur au format de la carte. |
| `publier_statistiques` | oui | Publie les statistiques du tableau de bord Énergie. |
| `url_catalogue` | dépôt public | Catalogue collectif des offres, téléchargé une fois par jour. Vide : seulement le catalogue livré avec l'add-on. |
| `rte_tempo` | oui | Lit la couleur de demain dans l'open data public de RTE (sans compte). |
| `signaux` | oui | Menu Tempo et réseau : Tempo, EJP, EcoWatt, intensité carbone et état Enedis, lus à la source sans compte. |
| `rte_ecowatt_cle` | vide | Clé de l'API RTE « Ecowatt » (gratuite), facultative : sans elle, la prévision vient de monecowatt.fr. |
| `grafana_password` | vide | Active un accès PostgreSQL en lecture seule pour Grafana. |
| `admin_password` | vide | Active un accès PostgreSQL en **lecture-écriture** (`linky_admin`) pour pgAdmin ou DBeaver. |
| `option_tarifaire` | `auto` | Option du compteur : `auto` (lue dans NGTF), ou forcée : `TEMPO`, `HC` (heures creuses), `BASE`. Règle les index lus, la grille de prix, les offres applicables et les noms des entités. |
| `source` | `ha` | Source des valeurs du ZLinky : `ha` (entités de Home Assistant) ou `mqtt` (lues directement dans Zigbee2MQTT). |
| `zlinky_mqtt_*` | vide, 1883, `zigbee2mqtt/Lixee` | Source `mqtt` : broker de Zigbee2MQTT (`zlinky_mqtt_hote`, `_port`, `_utilisateur`, `_mot_de_passe`, `_tls`) et topic du ZLinky (`zlinky_mqtt_topic`). |
| `mode_demo` | non | Fait tourner l'add-on sur un an de **données fictives**, dans une base séparée. |
| `debug` | non | Journal détaillé. |

**Section Réseau** (facultative) :
- **8100** : accès direct à l'interface, sans passer par Home Assistant avec un accès complet même pour un utilisateur non administrateur. Un **mot de passe facultatif** se règle dans **Réglages › Accès**. Ne l'ouvrez que sur un réseau local de confiance.
- **5432** : PostgreSQL pour Grafana (`grafana_password`, lecture seule) ou pgAdmin et DBeaver (`admin_password`, lecture-écriture).

---

## Premiers pas

1. **Démarrez l'add-on.** Il importe l'historique de Home Assistant, puis suit le compteur en temps réel. La page **Réglages › Compteur** en montre la progression.
2. **Choisissez votre offre** dans **Contrat › Mon offre** (par exemple EDF · Tempo · 6 kVA). L'add-on applique les prix et les abonnements de chaque période, puis recalcule tous les coûts.
3. **Importez l'historique EDF** (facultatif, mais recommandé) : dans l'espace client EDF, « Télécharger mes données » fournit une archive `mes-donnees-elec-….zip`. Déposez-la telle quelle dans **Réglages › Données et sauvegardes › Importer l'historique EDF**.
4. **Saisissez vos mensualités** dans **Par mois › Mensualité et abonnement**. Chaque ligne vaut à partir de son mois, et le mois de régularisation se saisit à 0 €.
5. **Ajoutez la carte** à un tableau de bord :
   ```yaml
   type: custom:content-card-linky-new
   entity: sensor.tic_linky_<PRM>_consumption
   ```
6. **Tableau de bord Énergie** : dans **Paramètres › Tableaux de bord › Énergie › Ajouter une consommation**, ajoutez les six statistiques `linky_tic:conso_…`, chacune avec son coût `linky_tic:cout_…`.

### Quelle carte choisir ?

Avec Linky TIC, commencez par la **Carte Enedis Linky New** : elle suffit dans la plupart des cas. Les autres sont facultatives.

| Votre besoin | Carte | Données utilisées |
|---|---|---|
| Historique, coûts, HC/HP, Tempo et puissance max | [Carte Enedis Linky New](https://github.com/Marlboro62/content-card-linky-new) | **Linky TIC** ou MyElectricalData new |
| La journée en direct, et le rachat solaire | [Cartes Linky TIC](https://github.com/Marlboro62/linky-tic-cards) | **Linky TIC**, avec l'export MQTT |
| Suivre un ZLinky **sans** l'add-on Linky TIC | [Carte ZLinky](https://github.com/Marlboro62/ZLinky-Card) | ZLinky, directement dans Home Assistant |
| Garder la carte Linky classique de MyElectricalData | [Carte Enedis Linky V2](https://github.com/Marlboro62/content-card-linky-v2) | MyElectricalData V1 ou V2 |
| Détailler puissance, facture, prix, EcoWatt… carte par carte | [Cartes Linky Énergie](https://github.com/Marlboro62/linky-energie-cards) | Capteurs de Home Assistant |
| Voir ce que coûte chaque appareil | [Carte Linky Appareils](https://github.com/Marlboro62/linky-appareils-card) | Prises et compteurs connectés |
| Suivre des panneaux solaires jour par jour | [Carte Linky Solaire](https://github.com/Marlboro62/linky-solaire-card) | Capteurs de production, d'import et d'export |

---

## Prix, factures et taxes

### Catalogue des offres

Les offres viennent du dépôt public [linky-tic-offres](https://github.com/Marlboro62/linky-tic-offres), alimenté par les utilisateurs. Il couvre une quinzaine de fournisseurs et plus de 200 grilles datées, dans 9 types d'offres : BASE, HC_HP, TEMPO, EJP, SEASONAL, BASE_WEEKEND, HC_WEEKEND, HC_NUIT_WEEKEND et FLEX.

**Proposer une offre avec le mode IA** (**Budget › Catalogue**) :
1. Choisissez le fournisseur, puis cliquez sur **Mode IA** et copiez le prompt dans votre IA (ChatGPT, Claude, Manus…). Le prompt contient déjà les offres connues, pour ne récupérer que les nouveautés.
2. Collez la réponse et cliquez sur **Vérifier**. L'add-on contrôle le format, la plausibilité des prix et les écarts avec le catalogue.
3. **Appliquer chez moi** l'utilise aussitôt, uniquement chez vous. **Proposer au catalogue commun** ouvre une issue préremplie sur GitHub. Après relecture, les grilles arrivent chez tout le monde.

### Prix de vos factures

Dans **Contrat › Saisie manuelle d'une grille**, chaque grille a une date de début et vaut jusqu'à la suivante. Elle contient les six prix du kWh, l'abonnement, ou les deux.
- **Prix TTC** : comme sur la grille tarifaire du fournisseur.
- **Prix HT, comme sur la facture** : recopiez les prix HT imprimés (par exemple « Évolution au 01/02/26 : … à 0,0796 €/kWh »). L'add-on ajoute l'accise et la TVA en vigueur à cette date, et la CTA à l'abonnement.

Pour plusieurs factures, vous pouvez aussi coller les grilles d'un coup, au format du catalogue, avec **Offres › Mode IA › Appliquer chez moi**, puis réappliquer l'offre dans **Contrat**.

### Comparatif des offres

La page **Budget › Comparer** reprend votre consommation réelle des 12 derniers mois (ou de la période choisie), demi-heure par demi-heure. Il la chiffre au **prix actuel** de chaque offre du catalogue, avec l'abonnement de votre puissance, puis classe les offres de la moins chère à la plus chère :
- **votre offre** (celle appliquée dans Contrat, ou votre grille saisie) est surlignée à son rang ;
- pour chaque offre, l'**écart** avec la vôtre est donné sur la période et **par mensualité**, et le tableau de bord propose la mensualité que vous auriez avec la moins chère ;
- les boutons de type (Base, HC/HP, Tempo…) filtrent le tableau.

Les **heures creuses des offres HC/HP** sont celles de votre point de livraison. Elles sont **lues sur votre compteur** : l'index distributeur du registre STGE bascule aux heures creuses fixées par Enedis, quelle que soit votre offre (30 derniers jours). Vous pouvez aussi les saisir, par exemple `22:00-06:00` ou `01:30-07:30, 12:30-14:30`. Pour les offres EJP, le comparatif utilise les **vrais jours EJP** du calendrier EDF (12 derniers mois). Les jours de sobriété Flex et de pointe saisonnière, inconnus pour le passé, sont pris égaux aux jours rouges Tempo : ces offres sont marquées **≈**.

### Détail de la facture

**Par mois** affiche le détail estimé de la facture sur la période choisie : énergie HT, accise sur l'électricité, abonnement HT (CTA comprise) et TVA. Les taux de taxes sont datés depuis 2022, y compris la TVA de l'abonnement à 5,5 % jusqu'au 31/07/2025. Vous pouvez les modifier dans la même page. L'abonnement est compté au prorata des jours quand il change en cours de mois.

---

## Couleurs Tempo

La **couleur du jour** est celle du jour Tempo, de 6 h à 6 h. Elle vient du registre **STGE** du compteur, sinon de **LTARF**. Pour l'historique, elle est déduite de l'index qui a monté.

La **couleur de demain** s'obtient de deux façons :
- **RTE** l'annonce vers 10 h 40. L'add-on la lit dans l'open data public de RTE (la source de la page « Calendrier Tempo » de services-rte.com) et l'affiche « Blanc (annonce RTE) ».
- **Le compteur** ne la reçoit d'Enedis qu'**à 20 h**, et certains jours pas du tout. Dès qu'il l'a, c'est sa couleur qui s'affiche.

Le tarif de chaque demi-heure est déterminé par l'index du compteur qui monte. Les heures creuses suivent donc exactement le compteur, y compris pour les offres à plages saisonnières.

---

## Signaux du réseau (menu Tempo et réseau)

Chaque signal est lu directement à sa source publique, sans compte et sans autre intégration :

| Carte | Source | Contenu |
|---|---|---|
| **Tempo** | RTE, open data | Couleur d'aujourd'hui et de demain, jours bleus, blancs et rouges utilisés et restants de la saison |
| **EJP** | EDF, API du site particulier.edf.fr | Aujourd'hui, demain, jours tirés et restants de la saison (22 jours du 1er novembre au 31 mars), derniers jours EJP. Ce calendrier réel sert aussi au comparatif des offres EJP |
| **Jours PP** | RTE, signaux PP du mécanisme de capacité | Aujourd'hui, demain et après-demain (PP, non-PP, en attente), prochaine annonce attendue, jours signalés sur 22 (dont 6 avant le 31 décembre), dates de la saison et règles d'annonce (J-2 midi, J-1 9 h 30, non-PP la veille à 19 h ; jamais les week-ends, fériés, 24 et 31 décembre) |
| **EcoWatt** | RTE | Signal heure par heure : production décarbonée, pas d'alerte, système tendu, coupures possibles. Sans compte : la prévision de J à J+3 lue comme le fait le site **monecowatt.fr** de RTE, et les jours passés en open data (ODRÉ). Quand aucun signal n'est publié pour un jour, il est « pas d'alerte », comme sur le site (marqué « par défaut »). Avec une clé gratuite de l'API RTE « Ecowatt » (option `rte_ecowatt_cle`), l'API est utilisée à la place |
| **Intensité carbone** | RTE éCO2mix, open data | gCO₂eq/kWh du réseau français au quart d'heure, part bas carbone et fossile, plus bas et plus haut sur 24 h, courbe horaire et CO₂ de votre consommation du jour |
| **État des services Enedis** | Page DataHub d'Enedis | Les 8 API Data Connect de production. Un incident Enedis n'empêche pas Linky TIC de fonctionner, puisqu'il lit le compteur |

Les données sont relues toutes les 15 à 60 minutes selon la source, et le bouton **Actualiser** les relit immédiatement. Si une source ne répond pas, la carte garde ses dernières données et l'indique.

## Historique d'avant le ZLinky (archive EDF)

L'archive « Télécharger mes données » de l'espace client EDF contient :

| Fichier | Usage |
|---|---|
| `mes-puissances-atteintes-30min` | Courbe Enedis à la demi-heure, sur 2 ans : les jours sont reconstruits avec la précision de la TIC |
| `mes-index-elec` | Index Tempo journaliers, sur 3 ans : ils donnent la couleur de chaque jour et couvrent les jours d'avant la courbe |
| `ma-puissance-max` | Puissance max de chaque jour |
| `ma-conso-quotidienne` | Contrôle seulement (valeurs arrondies au kWh) |

L'historique se raccorde **sans saut** aux premiers relevés du ZLinky, qui ne sont jamais remplacés. Un nouvel import remplace le précédent. Les fichiers ne quittent pas l'add-on.

### Pas client EDF : fichiers journaliers Enedis

Sur le site d'Enedis (« Mon compte » › Mes données), téléchargez vos données **journalières** : un fichier Excel `.xlsx`, ou un onglet enregistré en CSV (une ligne `jj/mm/aaaa;valeur` par jour), puis déposez-le dans **Réglages › Données et sauvegardes › Importer l'historique Enedis**. Valeurs en kWh ou en Wh, consommations ou index cumulés : tout est reconnu.

- La **consommation** est reprise en **option base**. En heures creuses ou en Tempo, un total par jour ne peut pas être réparti entre HC et HP ou entre couleurs : utilisez plutôt l'archive EDF, qui contient la courbe.
- La **production injectée** (panneaux solaires) est reprise dans toutes les options.
- Seuls les totaux par jour sont connus : la courbe et la puissance max de ces jours restent vides. L'index est reconstitué à rebours depuis le premier relevé du ZLinky (ou de l'import EDF), jusqu'au premier jour manquant du fichier.

## Production solaire et rachat EDF OA

Si votre compteur publie l'**index d'injection** (EAIT, vente du surplus), le menu **☀️ Production** apparaît : énergie injectée par jour (de minuit à minuit), par mois et par **année de contrat** (d'une date anniversaire à la suivante), avec le **revenu** du contrat de rachat. Le tarif d'un contrat OA est révisé chaque année : saisissez la date de mise en service et une ligne par tarif avec sa date d'effet ; chaque jour est payé au tarif en vigueur ce jour-là.

En source `ha`, indiquez l'entité de l'index d'injection dans l'option `entite_eait` ; avec Zigbee2MQTT, elle est lue d'office. L'export MQTT ajoute alors la production (aujourd'hui, hier, mois, année de contrat), le revenu et le **tarif de rachat**, utilisable comme prix de revente dans le tableau de bord Énergie de Home Assistant.

### Autoconsommation

Le Linky ne voit pas l'énergie solaire que vous consommez directement. Pour la connaître, Linky TIC lit la production de vos panneaux dans Home Assistant : ceux du tableau de bord **Énergie** sont repris d'office, sinon indiquez leur compteur d'énergie (kWh) dans l'option `entite_production` (plusieurs compteurs : séparés par des virgules). L'export reste l'index d'injection du Linky, `entite_eait`.

La page Production montre alors, par jour, par mois et sur l'année : production, export, énergie **autoconsommée**, **taux d'autoconsommation**, **part de vos besoins** couverte par le soleil et **économie** au prix de votre offre à l'heure de la consommation. L'historique vient des statistiques de Home Assistant, sur deux ans au plus. Une connexion à Home Assistant est nécessaire. Avec une batterie, l'énergie stockée compte comme autoconsommée.

---

## Exports

### InfluxDB et VictoriaMetrics (Réglages › Exports)

Les mesures sont au format « line protocol » d'InfluxDB, et VictoriaMetrics l'accepte sur `/write` :

| Mesure | Contenu |
|---|---|
| `linky_tic_jour` | Un point par jour, à minuit, heure de Paris : kWh, HC/HP, coûts, puissance max (tags `prm`, `couleur`) |
| `linky_tic_heure` | Un point par heure, couleur et tarif : `kwh`, `cout` |
| `linky_tic_courbe` | Un point par demi-heure : `puissance_w`, `kwh`, `cout` (tags `tarif`, `couleur`) |

Les paramètres à renseigner :
- **InfluxDB 1.8** : URL, base, utilisateur et mot de passe.
- **InfluxDB 2.x** : URL, organisation, bucket et jeton.
- **VictoriaMetrics** : URL (par exemple `http://victoria-metrics:8428`), plus utilisateur et mot de passe s'il y a lieu.

Le premier envoi transmet tout l'historique. Ensuite, les 3 derniers jours sont renvoyés à chaque passage, au minimum toutes les 15 minutes. Les boutons **Tester la connexion** et **Exporter maintenant** vérifient la configuration.

### Capteurs sans MQTT

La carte **Capteurs Home Assistant** (Réglages › Exports) crée une soixantaine de capteurs, même sans broker : **MQTT**, **Direct** (écrits par l'add-on, rien à installer) ou **YAML** (texte à coller dans `configuration.yaml`). Par défaut, aucun n'est ajouté. Détails dans la [documentation](linky_tic/DOCS.md).

### MQTT

Dans la carte **MQTT** de la page Réglages › Exports, toutes les informations de l'add-on sont publiées en JSON sur un broker, en messages conservés (retain), sous `<préfixe>/<PRM>/` (par défaut `linky_tic/<PRM>/`) :

| Topic | Contenu |
|---|---|
| `etat` | En ligne, version, heure de publication |
| `instantane` | Puissance, tarif et couleurs en cours, index du compteur, puissance max du jour |
| `consommation/aujourdhui`, `hier`, `semaine`, `mois`, `annee` | kWh, HC/HP, coût, puissance max |
| `consommation/7_jours` | Les 7 derniers jours |
| `mensuel` | Bilan du mois en cours face à la mensualité |
| `reseau/tempo`, `ejp`, `pp`, `ecowatt`, `carbone`, `enedis` | Signaux du réseau |
| `comparatif` | Votre offre, son rang et les 5 offres les moins chères |
| `prix` | Grille Tempo en vigueur (`BLEU`, `BLANC`, `ROUGE` × `HC`, `HP`, en €/kWh TTC) et abonnement mensuel, d'après l'offre choisie dans Contrat |

Réglages :
- **Broker de Home Assistant (Mosquitto)** : coché par défaut, l'hôte, le port et les identifiants sont fournis par le Supervisor. Décochez la case pour un autre broker (hôte, port, utilisateur, mot de passe, TLS).
- **Préfixe**, **QoS**, **retain** et **fréquence de publication** (5 minutes par défaut).

Les boutons **Tester la connexion** et **Publier maintenant** vérifient l'envoi. La carte **Messages MQTT** relit le broker et affiche les messages par catégorie.

#### Découverte Home Assistant

Cochée par défaut, la case **Découverte Home Assistant** publie aussi les messages de découverte MQTT : Home Assistant crée l'appareil **« Linky TIC »**, avec une soixantaine d'entités (puissance et taux de charge, couleurs Tempo du jour et du lendemain, index, consommation et coût par jour, semaine, mois et année, facture estimée du mois, solde des mensualités et régularisation estimée, conseil de puissance souscrite, jours Tempo, EJP et PP restants, EcoWatt, intensité carbone, état des API Enedis, rang de votre offre et économie possible, TIC en ligne, version). En Tempo, les index sont nommés par couleur et tarif (« Index HC Bleu »…) ; sinon EASF01 à EASF06, désactivés par défaut. L'index d'injection (EAIT) n'apparaît que si le compteur en a un.

L'entité **Prix du kWh en cours** (€/kWh TTC, couleur et heure en cours, d'après votre grille) se choisit dans le tableau de bord Énergie comme « entité avec le prix actuel » : Home Assistant chiffre alors aussi la consommation de chaque appareil suivi (prises connectées…). Les configurations de découverte ne sont renvoyées que si elles changent, et au moins une fois par heure.

Le solde et la régularisation suivent le **début de période** réglé dans la page Consommation › Années (le jour de votre facture annuelle). Après un déménagement, indiquez-y aussi « J'habite ici depuis le » : rien n'est compté ni estimé avant cette date.

- Les configurations sont publiées sous `<préfixe de découverte>/<composant>/linky_tic_<PRM>/<entité>/config` (préfixe `homeassistant` par défaut), toujours en messages conservés.
- Décocher la case efface ces configurations à la publication suivante : l'appareil disparaît de Home Assistant.
- Gardez **retain** coché : sinon les entités restent « inconnues » après un redémarrage de Home Assistant, jusqu'à la publication suivante.

Avec un **broker externe** relayé vers Home Assistant par un pont Mosquitto (`bridge.conf`), faites entrer les deux familles de topics (la carte MQTT affiche ces lignes avec votre PRM) :

```conf
topic linky_tic/<PRM>/# in 0
topic homeassistant/+/linky_tic_<PRM>/+/config in 0
```

### Grafana

Pour se connecter directement à la base :
1. Renseignez l'option `grafana_password`.
2. Ouvrez le port **5432** dans la section Réseau.
3. Dans Grafana, ajoutez une source de données **PostgreSQL** avec l'hôte `<IP de Home Assistant>:5432`, la base `linky_tic`, l'utilisateur `grafana_ro` et ce mot de passe, sans SSL.

L'accès est en lecture seule, sur toutes les tables de données (`jour`, `conso_horaire`, `courbe_30min`, `releve`, `grille_prix`, `mensualite`, `taux_taxes`…). Il est réservé au réseau local.

**Tableau de bord prêt à importer** : [`grafana/linky-tic.json`](grafana/linky-tic.json) (*Tableaux de bord › Nouveau › Importer*, puis choisissez la source PostgreSQL). Il montre la consommation et le coût de la période, la part des heures creuses, la consommation par jour en HC/HP, les jours par couleur et le calendrier Tempo, le coût par mois, la puissance max par jour et la courbe de charge à la demi-heure.

### Comparateur d'offres de JC144

La page **Consommation › Courbe 30 min** exporte un fichier `conso-courbe-30min_<PRM>_<début>-<fin>.csv` au format attendu par le [comparateur de JC144](https://github.com/JC144/EDF_Simulateur_Prix). Seuls les jours complets sont exportés. Ne renommez pas le fichier.

---

## Données et sauvegardes

- La base **PostgreSQL 17** est dans `/data/postgres`. Elle n'est jamais purgée, survit aux mises à jour et fait partie des sauvegardes de Home Assistant.
- La sauvegarde de l'add-on se fait **à chaud**, sans l'arrêter : juste avant, la base est copiée par `pg_dump` (copie cohérente) dans `/data/sauvegarde_ha` ; les fichiers de PostgreSQL, qui changent pendant la copie, ne sont pas sauvegardés. Après une restauration, l'add-on recrée la base depuis cette copie au démarrage.
- **Watchdog** : le Supervisor interroge `/api/sante` (interface et base) et relance l'add-on s'il ne répond plus.
- **TIC en ligne** : la page Réglages › Compteur et l'entité MQTT « TIC en ligne » signalent un ZLinky muet (aucune valeur depuis 15 minutes, ou ZLinky indisponible dans Home Assistant).
- Après un arrêt, les relevés manqués sont rattrapés depuis l'historique de Home Assistant, dans la limite de sa rétention (10 jours par défaut). Au-delà, les statistiques horaires des index gardent des jours justes, mais pas la courbe à la demi-heure.

---

## Corriger la base

Dans la page **Réglages › Données et sauvegardes**, carte « Corriger la base ». Chaque correction est ciblée, notée dans le journal, puis suivie du recalcul des jours concernés :
- **Couleur Tempo d'un jour** : elle est imposée, prioritaire sur celle du compteur, et peut être retirée pour revenir à la couleur relevée.
- **Relevés d'une période** : affichez les relevés d'une grandeur (index, puissance, courbe, STGE…) entre deux instants, puis supprimez ceux qui sont aberrants. Les jours sont recalculés en interpolant entre les relevés restants.
- **Recalcul** d'une période choisie.

**Accès complet** : avec l'option `admin_password` et le port 5432, connectez **pgAdmin** ou **DBeaver** sur `<IP de Home Assistant>:5432`, avec la base `linky_tic`, l'utilisateur `linky_admin` et ce mot de passe. L'accès est en lecture-écriture sur toutes les tables, sur le réseau local uniquement. Une erreur peut abîmer les données : téléchargez la base avant.

## Sauvegarder la base

- **Sauvegardes de Home Assistant** : la base en fait déjà partie. Home Assistant peut les envoyer vers **Google Drive**, **OneDrive**, **Home Assistant Cloud** ou un **NAS (Synology…) en SMB ou NFS**, dans *Paramètres › Système › Sauvegardes*.
- **Télécharger la base** (Réglages › Données et sauvegardes) : un fichier `linky_tic_AAAAMMJJ-HHMM.sql.gz` (export `pg_dump` en SQL compressé), à garder sur un PC. Il est lisible et restaurable partout, même sans Home Assistant.
- **Restaurer** : déposez ce fichier dans la même carte. La restauration est tout ou rien : en cas d'erreur, la base reste intacte. La base actuelle est d'abord copiée dans `/data/sauvegardes/avant_restauration.sql.gz`.
- **Sauvegardes automatiques** : jusqu'à 20 destinations, chacune avec sa fréquence et son nombre de copies (24 h et 7 copies par défaut). La base est envoyée à toutes en même temps, et une panne ne gêne pas les autres. La connexion est directe, sans rien régler dans Home Assistant :
  - **CIFS / SMB** (Synology, OpenMediaVault, Windows…) : `\\192.168.1.22\Partage\linky_tic`, avec un utilisateur et un mot de passe.
  - **NFS** : `192.168.1.22:/volume1/Partage/linky_tic`. Le serveur doit autoriser l'adresse IP de Home Assistant en lecture et écriture.
  - **Disque ou dossier** : un disque USB ou un partage déjà monté, par exemple `/share/USB/linky_tic`.
  - **Envoi automatique par WebDAV** : vers un **Synology** (paquet *WebDAV Server*, port HTTPS 5006), **Nextcloud** (`https://…/remote.php/dav/files/<utilisateur>/<dossier>/`), ownCloud, Box ou pCloud. Vous réglez la fréquence (24 h par défaut) et le nombre de copies gardées (7 par défaut, les plus anciennes sont supprimées). Les boutons **Tester** et **Envoyer maintenant** sont dans la même carte. Une case permet d'accepter un certificat auto-signé.

---

## Limites connues

- Le registre STGE doit être publié en hexadécimal, par exemple `833AD401`.
- Sur le ZLinky, STGE, LTARF, NGTF, SMAXSN-1, PREF et DATE ne sont pas envoyés spontanément (attributs en lecture seule). Les index, SMAXSN, SINSTS et CCASN le sont. La puissance max vient donc de SMAXSN, et une valeur republiée au retour du ZLinky (après « unavailable ») ne fixe pas la couleur Tempo.
- Les options **Tempo**, **heures creuses (HC/HP)** et **base** sont prises en charge (0.8.0). Les options EJP, week-end ou saisonnières du compteur ne le sont pas encore : choisissez l'option la plus proche dans `option_tarifaire`.
- Hors Tempo, l'import des fichiers EDF reprend la courbe à la demi-heure, avec les heures creuses de votre contrat (à vérifier avant l'import), mais pas les index journaliers du fichier.

---

## Développement

### Architecture

```
ZLinky ──► Zigbee2MQTT ou ZHA ──► entités HA ──► API WebSocket (état, historique, statistiques)
                                                         │
                     open data RTE (couleur de demain) ──┤
                     catalogue linky-tic-offres ─────────┤
                                                         ▼
                              add-on Linky TIC (Python 3.12, aiohttp, asyncpg)
                              ├─ relevés bruts ──────────► PostgreSQL 17 (/data, jamais purgé)
                              ├─ calcul : demi-heures → heures → jours, couleurs, coûts, puissance max
                              ├─ capteur ────────────────► POST /api/states
                              ├─ statistiques Énergie ───► recorder/import_statistics
                              ├─ exports ────────────────► InfluxDB, VictoriaMetrics
                              └─ interface (ingress 8099, direct 8100)
```

| Fichier (`linky_tic/app/linky_tic/`) | Rôle |
|---|---|
| `stge.py`, `tarifs.py` | Décodage de STGE et LTARF, jour Tempo, couleur de demain |
| `decoupage.py`, `moteur.py` | Relevés → demi-heures, heures, jours ; couleurs, coûts, puissance max |
| `format_carte.py` | Attributs du capteur au format de la carte |
| `historique.py`, `ha.py` | Client Home Assistant, lecture de l'historique et des statistiques |
| `source_mqtt.py` | Lecture directe du ZLinky dans Zigbee2MQTT (option `source: mqtt`), sans passer par Home Assistant |
| `config.py`, `configuration.py` | Options de l'add-on ; assistant de configuration hors Home Assistant OS (conteneur LXC…) |
| `service.py` | Import, temps réel, calcul périodique, publication, exports, RTE |
| `rte.py` | Couleurs Tempo de l'open data RTE |
| `mensuel.py`, `facturation.py` | Bilan mensuel, mensualités, détail de la facture, conversion HT → TTC |
| `offres.py`, `catalogue_offres.py` | Catalogue des offres, contribution, vérification |
| `prix.py` | Grilles de prix datées : prix en vigueur chaque jour |
| `import_edf.py` | Lecture de l'archive EDF et reconstruction des index |
| `import_enedis.py` | Lecture des fichiers journaliers Enedis (.xlsx, .csv) |
| `logement.py` | Étiquette énergie estimée du logement (barème du DPE) |
| `production.py` | Production injectée par jour et revenu du contrat de rachat (EDF OA) |
| `mqtt_export.py` | Export MQTT : topics, publication, lecture des messages conservés |
| `capteurs.py` | Capteurs Home Assistant sans MQTT : écriture directe et configuration YAML |
| `exports.py`, `jc144.py` | Line protocol (InfluxDB, VictoriaMetrics), CSV pour JC144 |
| `signaux.py` | Tempo (saison), EJP (EDF), EcoWatt, intensité carbone (éCO2mix), état des services Enedis |
| `puissance.py` | Puissance souscrite : jours proches du seuil, conseil (garder, baisser ou monter d'un cran) |
| `notifications.py` | Notifications Home Assistant, chaque alerte envoyée une seule fois |
| `comparatif.py` | Comparatif : ventilation de la consommation, prix par type d'offre, classement et écarts |
| `sauvegarde.py` | Export (`pg_dump`), restauration (`psql`), envoi WebDAV avec rotation |
| `demo.py` | Mode démo : calendrier Tempo et courbe fictifs, client Home Assistant simulé, démo sur PC |
| `db.py`, `migrations/` | Base PostgreSQL et migrations |
| `web.py`, `web/` | API JSON et interface (HTML, JS et CSS sans dépendance) |

### Tests

```powershell
cd linky_tic\app
py -3.12 -m venv ..\..\.venv
..\..\.venv\Scripts\python -m pip install -e ".[dev]"
..\..\.venv\Scripts\python -m pytest -q
```

- **Logique couverte** : STGE, découpage (changements d'heure compris), coûts avec grilles datées, format du capteur, historique, mensualités, facturation, catalogue, exports, CSV JC144, import EDF, saisie des prix, couleur de demain, mode démo, corrections, export et restauration (PostgreSQL réel), envoi WebDAV (faux serveur).
- **Données réelles** : les index réels du ZLinky de novembre et décembre 2026, comparés aux données Enedis, avec moins de 0,2 kWh et 5 centimes d'écart par jour.
- **Base réelle** : `test_base_postgres.py` démarre un PostgreSQL portable (`pgserver`), ou utilise `LINKY_TIC_TEST_DSN`.

La CI (`.github/workflows/build.yml`) lance les tests, puis construit l'image pour amd64 et aarch64. Sur `main`, elle publie sur ghcr.io les images d'une nouvelle version de `config.yaml` (`ghcr.io/marlboro62/amd64-linky-tic` et `aarch64-linky-tic`) ; une version déjà publiée n'est jamais écrasée. Elle essaie aussi le profil AppArmor (`linky_tic/apparmor.txt`) : l'essai de la sauvegarde à chaud est rejoué avec le conteneur confiné, et le moindre refus fait échouer la CI.

### Démo en ligne

La démo de GitHub Pages (`demo/`) est un instantané de la démo locale : [`.github/scripts/demo_en_ligne.py`](.github/scripts/demo_en_ligne.py) relève les requêtes faites par l'interface dans le journal de la démo, enregistre chaque réponse dans `demo/donnees/` et copie l'interface avec [`demo-en-ligne.js`](.github/scripts/demo-en-ligne.js), qui fige l'horloge et sert ces réponses. Pour la régénérer :

```powershell
cd linky_tic\app
$env:LINKY_TIC_DEMO_SOLAIRE = "1"   # avec la production solaire fictive
..\..\.venv\Scripts\python -m linky_tic.demo > demo.log 2>&1   # dans un autre terminal, laissé ouvert
cd ..\..
.venv\Scripts\python .github\scripts\demo_en_ligne.py --journal linky_tic\app\demo.log --onglets
```

### Versions

Version stable en cours : [la dernière publiée](https://github.com/Marlboro62/linky-tic-addon/releases/latest). Le numéro est le même dans `config.yaml`, `__init__.py`, `pyproject.toml` (forme PEP 440) et `CHANGELOG.md`. Le détail de chaque version, bêtas comprises, est dans [linky_tic/CHANGELOG.md](linky_tic/CHANGELOG.md).

---

## Soutien et licence

Les retours et suggestions sont les bienvenus dans les [issues](https://github.com/Marlboro62/linky-tic-addon/issues). Si l'add-on vous rend service, un [café](https://www.buymeacoffee.com/Marlboro62) ou un [Ko-fi](https://ko-fi.com/M4M2QL45X) fait toujours plaisir.

Licence : propriétaire, tous droits réservés. Usage personnel et non commercial autorisé ; toute autre utilisation (modification, redistribution, reprise du code, usage commercial) demande l'accord écrit de l'auteur. Détails et historique dans [LICENSE](LICENSE). Linky TIC n'est affilié ni à Enedis, ni à RTE, ni à EDF, ni à LiXee.
