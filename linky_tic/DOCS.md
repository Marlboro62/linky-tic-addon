# Linky TIC

Consommation par jour, heures creuses et pleines par couleur Tempo, coûts, puissance maximale, courbe à la demi-heure, mensualités et détail de la facture, calculés **à partir de la seule TIC du Linky**, lue par un **LiXee ZLinky** (Zigbee2MQTT ou ZHA). Sans passerelle, sans compte et sans quota Enedis : tout vient du compteur, en temps réel. Tout l'historique reste dans la base PostgreSQL de l'add-on, et l'add-on ne dépend d'aucune autre intégration.

## Prérequis

- Un Linky en **mode standard** (TIC standard), avec un **LiXee ZLinky** appairé dans Zigbee2MQTT ou ZHA.
- Les entités du ZLinky activées dans Home Assistant : index `EASF01` à `EASF06`, `EAST`, `LTARF`, `STGE`, `SMAXSN`, `SMAXSN-1`, `CCASN`, `PREF`, `PRM`.
  Certaines sont désactivées par défaut : activez-les dans la fiche de l'appareil. Les valeurs par défaut des options (`sensor.lixee_…`) sont celles de Zigbee2MQTT pour un appareil nommé `lixee` ; indiquez les vôtres si besoin.
- Le recorder de Home Assistant (activé par défaut). L'historique déjà enregistré est importé au premier démarrage.

**Linky en mode historique** (réglage d'origine de beaucoup de compteurs) : la plupart des fonctions marchent, avec moins de données. La puissance souscrite, donnée en ampères, est convertie en kVA, et la puissance max du jour est estimée d'après la puissance instantanée, lissée sur environ 2 minutes comme le fait le compteur : un pic bref compte peu, comme chez Enedis. Le mode standard se demande à votre fournisseur d'électricité ; faites une sauvegarde avant le changement, car les index et les noms des entités changent.

## Ce que fait l'add-on

1. **Au premier démarrage**, il importe l'historique de Home Assistant :
   - les statistiques long terme des index (horaires, conservées sans limite par HA) ;
   - l'historique détaillé (courbe CCASN, puissance max, STGE, LTARF), sur la durée de rétention du recorder (10 jours par défaut).
2. **Ensuite**, il suit les entités en temps réel par l'API WebSocket de Home Assistant. À chaque redémarrage, il rattrape le trou depuis le dernier relevé.
3. **Toutes les 5 minutes**, il recalcule les trois derniers jours et publie :
   - le capteur **`sensor.tic_linky_<PRM>_consumption`**, au format attendu par la carte [content-card-linky-new](https://github.com/Marlboro62/content-card-linky-new), qui le lit sans modification ;
   - des **statistiques externes** pour le tableau de bord Énergie : `linky_tic:conso_<couleur>_<hc|hp>` (kWh) et `linky_tic:cout_<couleur>_<hc|hp>` (€).

## Historique d'avant le ZLinky (EDF)

Dans l'espace client EDF, « Télécharger mes données » fournit une archive `mes-donnees-elec-….zip`. Déposez-la dans **Réglages › Données et sauvegardes**, carte « Importer l'historique EDF ». Avec un contrat heures creuses, vérifiez d'abord vos plages, par exemple `01:00-07:00, 14:30-16:30` : elles servent à répartir la courbe entre HC et HP. Si elles ont changé, indiquez aussi la date et les anciennes.
- **Courbe à la demi-heure** (2 ans) : les jours sont reconstruits avec la même précision que la TIC.
- **Index journaliers** (3 ans) : ils donnent la couleur de chaque jour et les jours d'avant la courbe, au kWh près.
- **Raccord** : l'historique se raccorde sans saut à vos premiers relevés ZLinky, qui ne sont jamais remplacés.
- **Sauvegarde** : les fichiers ne quittent pas l'add-on ; les données importées sont dans la base, donc dans les sauvegardes HA.

## Historique de MyElectricalData

Vous utilisiez MyElectricalData ? Ses anciennes années peuvent être reprises, au total par jour. Faites d'abord une sauvegarde.

**Avec une sauvegarde de son add-on** (toutes les années d'un coup) :
1. Dans Home Assistant, *Paramètres › Système › Sauvegardes*, créez une sauvegarde de MyElectricalData seul, puis **téléchargez-la** : Home Assistant la déchiffre s'il le faut.
2. Choisissez le fichier `.tar` dans **Réglages › Données et sauvegardes**, carte « Importer l'historique MyElectricalData », puis cliquez sur **Importer**.

**Avec le fichier de sa base** (Docker, ou version 1) : arrêtez MyElectricalData et choisissez `cache.db`, à côté de son `config.yaml` (version 1), ou `myelectricaldata.db` (version 2). Dans l'add-on, celui de la version 2 est dans un dossier privé : passez par la sauvegarde. Une installation avec PostgreSQL ne peut pas être lue ainsi.

Ce fichier contient aussi vos jetons d'accès : ne le partagez pas. L'add-on n'y lit que la consommation par jour, puis efface sa copie. S'il contient plusieurs compteurs, seul celui de Linky TIC est repris.

**Sans le fichier** : dans la page Consommation de MyElectricalData, cliquez sur la **petite flèche de la carte d'une année**, puis collez dans la même carte. La flèche ne copie rien si la page est ouverte en `http://`. Le bouton « Export JSON » du haut ne copie que les totaux annuels.

- **Jours remplis** : seulement ceux sans aucune mesure. Les relevés du ZLinky et les imports EDF ou Enedis ne sont jamais modifiés.
- **Coût** : en option Base, il est calculé avec vos prix. En HC/HP et en Tempo, ni la répartition ni le coût ne sont connus.
- **Tableau de bord Énergie** : ces jours n'y sont pas envoyés, car il lui faut des valeurs par heure.
- **Retirer** : choisissez une année, ou toutes, puis cliquez sur **Retirer**. Utile pour une première année presque vide. Vos jours mesurés ne changent pas.

## Calculs

- **Jour** : de minuit à minuit, heure de Paris, comme Enedis. La consommation d'un index sur une journée est sa différence entre les deux minuits, interpolée entre les relevés qui les encadrent.
- **HC/HP par couleur** : directement par index (EASF01 Bleu HC … EASF06 Rouge HP). La nuit de 0 h à 6 h compte donc en heures creuses de la couleur de la veille, comme sur la facture.
- **Couleur Tempo du jour** (de 6 h à 6 h) : lue dans le registre STGE, sinon dans LTARF, sinon déduite de l'index qui a monté (pour l'historique).
- **Couleur de demain** : RTE l'annonce vers 10 h 40 ; l'add-on la lit dans l'open data public de RTE (option `rte_tempo`) et l'affiche « (annonce RTE) ». Le compteur ne la reçoit d'Enedis qu'à 20 h ; dès qu'il l'a, c'est la sienne qui s'affiche.
- **Coûts** : chaque heure, au prix de la grille en vigueur ce jour-là pour sa couleur et son tarif.
- **Puissance max** : SMAXSN au fil de la journée, avec l'heure ; SMAXSN-1, publié le lendemain, fait foi pour la valeur.
- **Courbe 30 min** : CCASN, la courbe de charge du Linky (puissance moyenne de chaque demi-heure). Sinon, d'après les index.

**Déménagement** : dans **Consommation › Années**, « J'habite ici depuis le » (facultatif) fixe votre date d'arrivée. Rien n'est compté, attendu ni estimé avant ce jour : ni consommation, ni abonnement, ni mensualité d'un mois antérieur. Les mois à venir sont estimés sans l'ancien logement.

**Compteur triphasé** : les kWh et les coûts comptent les trois phases. Pour la puissance instantanée, choisissez l'entité `SINSTS` (total), pas `SINSTS1` ; en lecture directe de Zigbee2MQTT, c'est automatique. Le ZLinky ne donne que le maximum de chaque phase : l'add-on ne conseille donc pas de puissance souscrite. Si le compteur est mal reconnu, réglez-le dans **Logement › Puissance**.

## Interface

Le panneau est visible par tous les utilisateurs de Home Assistant. Un utilisateur **non administrateur** est en **lecture seule** : le menu Réglages et les saisies sont masqués, et l'add-on refuse ses modifications. Pour retirer le menu d'un profil, modifiez la barre latérale de ce profil.

| Menu | Pages |
|---|---|
| **Accueil** | Aujourd'hui, hier, semaine, mois, année, puissance max, 30 derniers jours et saison Tempo |
| **Consommation** | **Années** (civiles, et par période de contrat dont la date de début se règle, par exemple 13/10), **Mois** (comparaison entre années, HC/HP sur 12 mois), **Jours** (par couleur et par tarif, export CSV), **Courbe 30 min**, **Appareils** (facultative, voir plus bas) |
| **Production** | Avec des panneaux solaires : **Résumé** (production, autoconsommation, export), **Années**, **Mois**, **Jours** |
| **Budget** | **Bilan mensuel** (coût comparé à la mensualité, statut « Économie », « Normal » ou « Dépassement » à 5 %, solde et régularisation estimée, taxes), **Mon offre** (choix dans le catalogue ou grille saisie à la main), **Comparer**, **Catalogue** (et mode IA pour proposer des offres) |
| **Tempo et réseau** | **Tempo** (et EJP), **EcoWatt et pointes**, **Carbone**, **Enedis** |
| **Logement** | **Étiquette énergie**, **Puissance** |
| **Réglages** | **Compteur** (et journal), **Alertes**, **Exports**, **Données et sauvegardes** (imports, corrections, sauvegardes), **Accès** (mot de passe), **Configuration** (hors Home Assistant OS), **Aide et contact** (problème, idée, question, soutien) |

**Deux menus au choix**, avec le bouton placé à gauche de celui du thème, en haut à droite : **en haut**, avec les pages du menu ouvert en onglets (par défaut), ou **à gauche**, avec toutes les pages visibles. Sur téléphone, le menu à gauche se replie derrière un bouton. Le thème suit Home Assistant, ou reste sombre ou clair. Ces deux choix sont gardés par chaque navigateur : votre PC et votre téléphone peuvent être réglés différemment.

Les longs tableaux et les réglages rares sont repliés : cliquez sur leur titre pour les ouvrir. Un point rouge sur Tempo et réseau, ou jaune sur Réglages, signale une alerte ; survolez-le pour la lire. Le point jaune prévient notamment d'une sauvegarde ou d'un export en échec, d'un export activé mais mal réglé, et d'un second Linky TIC qui publie le même compteur par MQTT (par exemple la version stable et la bêta ensemble) : arrêtez alors l'un des deux. Les anciens liens directs (`#/etat`, `#/prix`…) ouvrent la page qui a remplacé l'onglet.

## Étiquette énergie estimée

**Logement › Étiquette énergie** donne une note de A à G d'après votre consommation réelle des 12 derniers mois. **Ce n'est pas un DPE** : un DPE se calcule sur le bâti, par un diagnostiqueur. La note dépend ici de vos habitudes et de l'hiver.

- **À saisir** : surface, occupants, chauffage principal et d'appoint, eau chaude. Avec du bois, du gaz, du fioul, du pétrole, du propane ou un réseau de chaleur, indiquez aussi la quantité annuelle : sans elle, aucune note n'est affichée, car elle serait trop bonne.
- **Il faut un an de relevés** (329 jours sur 365, répartis sur tous les mois). Un historique EDF ou Enedis importé convient.
- **Usages comptés**, comme dans un DPE : chauffage, eau chaude, climatisation, éclairage, ventilation. Le Linky ne les distingue pas, ils sont donc estimés : le chauffage électrique est ce que vous consommez d'octobre à mai en plus d'une journée d'été ; l'eau chaude vaut 800 kWh par personne avec un cumulus, 300 avec un ballon thermodynamique ou solaire, sauf si vous saisissez sa consommation réelle (sous-compteur, prise ou module de mesure) ; l'éclairage et la ventilation, 2 kWh/m² chacun. « Tout compris » ajoute l'électroménager, la cuisson et le reste.
- **Barème** : seuils officiels du DPE (arrêtés du 31 mars 2021 et du 25 mars 2024, petites surfaces comprises), la moins bonne des deux notes énergie et CO₂. L'électricité compte pour 1,9 en énergie primaire, puis 1,7 à partir du 1er janvier 2027.
- **Équivalences** : gaz en kWh de la facture, fioul 9,97 kWh par litre, pétrole pour poêle 9,6 kWh par litre, propane 12,57 kWh par kg, granulés 4,6 kWh par kg, bûches 1 600 kWh par stère (très variable selon le bois et son humidité).
- **Poêle à pétrole mobile** : il est compté ici, car c'est votre consommation réelle. Un vrai DPE l'ignore et retient le chauffage installé, même éteint.
- L'électricité solaire que vous consommez directement n'est pas vue par le Linky : elle n'est pas comptée.

## Consommation et coût par appareil

La page **Consommation › Appareils** est masquée par défaut : activez l'option `page_appareils`, puis redémarrez l'add-on. Elle reprend les « Appareils individuels » du tableau de bord Énergie de Home Assistant (*Paramètres › Tableaux de bord › Énergie*), avec leur historique. Un appareil absent de cette liste n'apparaît pas : ajoutez-y son capteur d'énergie (kWh).

- **Mon contrat** : compte depuis la date de votre choix. Remise à zéro d'un clic, ou chaque année à la date réglée.
- **Année civile** : du 1er janvier au 31 décembre, remise à zéro automatique.
- **Période libre** : entre deux dates, ou depuis un clic sur **Remettre à zéro**.

Le coût est calculé heure par heure avec les prix de votre offre : heures creuses et pleines, et couleur du jour en Tempo. Une remise à zéro n'efface rien dans Home Assistant : le bilan de la période finie est gardé dans **Périodes précédentes**, et une remise à zéro faite à la main peut être annulée. **Sauvegarde SQL** télécharge toute la base de l'add-on ou l'envoie vers vos destinations de sauvegarde.

Le signe ⚠️ indique des heures écartées, car l'appareil y dépassait la consommation de toute la maison (compteur qui rattrape son total après une coupure). Le signe ≈ indique une valeur estimée d'après la puissance, quand le compteur de l'appareil n'avance pas.

**Firmware du ZLinky** : la version installée est affichée en haut de page (verte à jour, orange une version de retard, rouge à partir de deux). Une fenêtre s'ouvre une fois par navigateur quand LiXee publie une [nouvelle version stable](https://github.com/fairecasoimeme/Zlinky_TIC/releases) ; cliquez sur la pastille pour la revoir. La version vient de Home Assistant (Zigbee2MQTT ou ZHA) ou, en source MQTT, du message de Zigbee2MQTT. Rien n'est envoyé, et Linky TIC ne lance jamais la mise à jour lui-même.

## Réseau

**Tempo, 14 prochains jours** : couleur publiée par RTE, rouge annoncé par un signal PP, ou couleurs encore possibles. Depuis le 1er novembre 2026, un jour PP est un jour rouge Tempo : RTE le signale souvent deux jours avant, donc avant la couleur officielle, publiée la veille. Les couleurs possibles suivent les règles : dimanche toujours bleu, pas de rouge le week-end, les jours fériés, les 24 et 31 décembre ni d'avril à octobre, et un nombre de rouges encadré à chaque fin de mois (3 au plus fin novembre, 6 fin décembre, de 13 à 19 fin janvier, de 20 à 22 fin février, 22 fin mars). Une phrase indique combien de rouges il reste à placer d'ici la prochaine échéance ; un rouge est « attendu » quand tous les jours restants sont nécessaires pour y arriver. « En attente » ne veut pas dire bleu. Seule la couleur publiée par RTE fait foi.

Menu **Tempo et réseau**, lu directement aux sources publiques, sans compte :
- **Tempo** (RTE) : aujourd'hui, demain, jours utilisés et restants de la saison ;
- **EJP** (EDF) : aujourd'hui, demain, jours tirés et restants. Le calendrier réel sert aussi au comparatif ;
- **jours PP** (RTE, mécanisme de capacité) : aujourd'hui, demain, après-demain, prochaine annonce, jours signalés sur 22 (dont 6 avant le 31 décembre) et règles d'annonce ;
- **EcoWatt** (RTE) : signal heure par heure de J à J+3, lu sans compte comme sur monecowatt.fr (un jour sans signal publié est « pas d'alerte », comme sur le site). Avec une clé gratuite de l'API RTE « Ecowatt » (option `rte_ecowatt_cle`), l'API est utilisée à la place ;
- **intensité carbone** (RTE éCO2mix) : gCO₂eq/kWh, part fossile, plus bas et plus haut sur 24 h, CO₂ de votre consommation du jour ;
- **état des services Enedis** (DataHub) : les API Data Connect de production.

## Comparatif des offres

**Budget › Comparer** : votre consommation réelle de la période (par défaut les 12 derniers mois), chiffrée au prix actuel de chaque offre du catalogue pour votre puissance, abonnement compris. Les offres sont classées de la moins chère à la plus chère. Votre offre est surlignée à son rang, et chaque ligne donne l'écart avec elle sur la période et par mensualité. Indiquez les heures creuses de votre point de livraison pour les offres HC/HP (par défaut 22:00-06:00). Les offres EJP utilisent les vrais jours EJP du calendrier EDF. Pour les jours Flex et de pointe, les jours rouges Tempo servent d'approximation (offres marquées ≈).

## Notifications et puissance souscrite

- **Notifications** (Réglages › Alertes) : jour rouge ou blanc demain, jour rouge annoncé deux jours avant, jour PP ou EJP demain, EcoWatt orange ou rouge, mensualité dépassée, puissance proche de la limite, ZLinky muet. Une seule fois par alerte, en notification persistante ou vers `notify.mobile_app_…`.
- **Puissance souscrite** (Logement › Puissance) : maximum sur un an, jours au-dessus de 90 % et 100 %, conseil et écart d'abonnement.
- Les heures creuses du comparatif sont lues sur le compteur (index distributeur du STGE). Un tableau de bord Grafana prêt à importer est fourni (`grafana/linky-tic.json` du dépôt).

## Catalogue collectif des offres

Les offres viennent du dépôt public [linky-tic-offres](https://github.com/Marlboro62/linky-tic-offres). Le catalogue est livré avec l'add-on, puis téléchargé une fois par jour.

Pour proposer des offres nouvelles ou mises à jour :
1. **Budget › Catalogue** : choisissez le fournisseur, puis cliquez sur **Mode IA**.
2. Copiez le prompt dans votre IA. Il contient les offres déjà connues, pour ne récupérer que les nouveautés.
3. Collez la réponse, puis cliquez sur **Vérifier**. L'add-on contrôle le format, la plausibilité des prix et les différences avec le catalogue.
4. Choisissez ensuite :
   - **Appliquer chez moi** : utilisable tout de suite, annulable ;
   - **Proposer au catalogue commun** : ouvre une issue préremplie, à envoyer avec votre compte GitHub.
5. Après la relecture d'un modérateur, la contribution arrive chez tous les utilisateurs.

## Prix Tempo

Le plus simple : **Budget › Mon offre** (catalogue). La saisie manuelle reste possible sur la même page : une grille a une date de début, s'applique jusqu'à la suivante et contient les six prix du kWh, l'abonnement mensuel, ou les deux. Après chaque modification, tous les coûts sont recalculés.

**Depuis une facture** : choisissez « Prix HT, comme sur la facture » et recopiez les prix HT imprimés (« Évolution au 01/02/26 : … à 0,0796 €/kWh ») ; l'add-on ajoute l'accise et la TVA en vigueur à la date de début, et la CTA à l'abonnement.

**Détail de la facture** (Budget › Bilan mensuel) : énergie HT, accise, abonnement HT (CTA comprise) et TVA, avec des taux datés depuis 2022 (TVA de l'abonnement à 5,5 % jusqu'au 31/07/2025), modifiables dans la même page. L'abonnement est compté au prorata des jours quand il change en cours de mois.

Au premier démarrage, aucune grille n'est définie : choisissez votre offre dans **Contrat → Mon offre** (ou saisissez une grille) pour que les coûts soient calculés. L'add-on ne dépend d'aucune autre intégration.

## Options

| Option | Rôle |
|---|---|
| Entités `entite_*` | Entités du ZLinky. Valeurs par défaut : `sensor.lixee_…` (Zigbee2MQTT, appareil nommé `lixee`). |
| `entite_eait` | Facultatif : index de l'énergie solaire envoyée sur le réseau (injection), affichée dans la page Production. |
| `entite_production` | Facultatif : compteur d'énergie (kWh) de vos panneaux dans Home Assistant, pour l'autoconsommation. Vide : les panneaux du tableau de bord Énergie. |
| `nom_capteur` | Nom du capteur publié. S'il est vide, l'add-on utilise `sensor.tic_linky_<PRM>_consumption`. Gardez `linky_<PRM>_` dans le nom, pour que la carte affiche le PRM. |
| `nb_jours` | Nombre de jours dans les attributs du capteur. |
| `prm` | PRM à 14 chiffres (sur la facture), si la TIC ne le donne pas. Remplace celui de `entite_prm`. |
| `puissance_souscrite_kva` | Remplace la valeur lue dans PREF. Une valeur en ampères (60 A en monophasé, 20 A en triphasé) est convertie en kVA toute seule. |
| `publier_capteur`, `publier_statistiques` | Désactivez-les pour un essai sans rien écrire dans Home Assistant. |
| `url_catalogue` | Catalogue collectif des offres, téléchargé une fois par jour. Vide : seulement le catalogue livré avec l'add-on. |
| `page_appareils` | Affiche la page **Consommation › Appareils** : kWh et coût de chaque appareil du tableau de bord Énergie. Désactivée par défaut. |
| `rte_tempo` | Lit la couleur de demain dans l'open data public de RTE (sans compte). |
| `grafana_password` | Active l'accès PostgreSQL en lecture seule pour Grafana (voir plus bas). |
| `admin_password` | Active l'accès PostgreSQL en lecture-écriture (`linky_admin`) pour pgAdmin ou DBeaver. |
| `mode_demo` | Données fictives dans une base séparée, sans Home Assistant. |
| `signaux` | Menu Tempo et réseau (Tempo, EJP, EcoWatt, carbone, état Enedis). |
| `rte_ecowatt_cle` | Clé de l'API RTE « Ecowatt » (facultatif ; sans clé : monecowatt.fr). |
| `debug` | Journal détaillé. |

Dans les journaux, le PRM est remplacé par un numéro factice qui commence par `00000`, toujours le même sur votre installation : vous pouvez les partager pour demander de l'aide. Pour voir le vrai numéro, cliquez sur **Afficher le vrai** dans **Réglages › Compteur**. Les capteurs, les topics MQTT et les exports gardent le vrai.

## Carte Lovelace

```yaml
type: custom:content-card-linky-new
entity: sensor.tic_linky_<PRM>_consumption
```

La journée en cours (kWh depuis minuit, coût, HC/HP, couleur) est dans un second capteur, `sensor.tic_linky_<PRM>_today`, mis à jour toutes les 5 minutes. La carte le trouve seule à partir de sa version 0.19.0, sans MQTT : laissez son option `today` vide.

Un capteur existant d'une autre intégration n'est pas touché : les deux peuvent coexister le temps de comparer.

## Exports et Grafana

**Exports** (Réglages › Exports) : vers InfluxDB (1.8 ou 2.x) ou VictoriaMetrics, au format « line protocol ».
- **InfluxDB** : les 3 derniers jours sont renvoyés à chaque fois et remplacent les points précédents.
- **VictoriaMetrics** : il garderait toutes les copies. Chaque point part donc une seule fois, quand il est terminé ; le
  total d'un jour arrive le lendemain, vers 1 h. **Effacer et tout renvoyer** efface les données Linky TIC de ce compteur
  (et celles enregistrées sans numéro de compteur), puis renvoie l'historique de l'add-on : à faire une fois si vous exportiez déjà avant la 3.0.0 (les sommes étaient trop
  élevées), ou après un import EDF ou une correction.
- **Mesures** :
  - `linky_tic_jour` : un point par jour, à minuit (heure de Paris) ;
  - `linky_tic_heure` : par heure, avec les tags `couleur` et `tarif` ;
  - `linky_tic_courbe` : par demi-heure, avec la puissance moyenne, les kWh et le coût.
- **Fréquence** : tout l'historique au premier envoi, puis les 3 derniers jours à chaque passage (15 min au minimum).

**Capteurs Home Assistant** (Réglages › Exports) : une soixantaine de capteurs pour vos tableaux de bord et automatisations, au choix :

| Mode | Pour qui | À savoir |
|---|---|---|
| **Aucun** (par défaut) | vous utilisez seulement la carte Linky | rien n'est ajouté |
| **MQTT** | vous avez un broker (Mosquitto) | un appareil « Linky TIC » complet |
| **Direct, sans MQTT** | vous n'avez pas de broker | rien à installer ; les capteurs reviennent après un redémarrage de Home Assistant, mais ne se renomment pas dans son interface |
| **YAML, sans MQTT** | vous n'avez pas de broker et voulez de vrais capteurs | texte à coller une fois dans `configuration.yaml`, puis redémarrer |

En changeant de mode, les capteurs de l'ancien mode **MQTT** ou **Direct** sont retirés ; ceux du mode YAML disparaissent quand vous retirez le texte. Un capteur du même nom fourni par une autre intégration n'est jamais écrasé. Avec un seul compteur, ne changez rien au **préfixe** ; pour un second, mettez un autre nom, par exemple `linky_pac`. Le texte YAML ne contient pas votre numéro de compteur. En mode YAML, Home Assistant lit `/api/capteurs/valeurs` : l'interface n'a pas de mot de passe hors Home Assistant OS, gardez-la sur votre réseau local.

**MQTT** (Réglages › Exports) : toutes les informations en JSON sous `linky_tic/<PRM>/` (consommation, instantané, mensuel, réseau, comparatif), en messages conservés. Le broker de Home Assistant (Mosquitto) est utilisé par défaut, avec ses identifiants automatiques ; un autre broker peut être saisi (hôte, port, identifiants, TLS). La carte « Messages MQTT » relit le broker. Avec la **découverte Home Assistant** (cochée par défaut), Home Assistant crée l'appareil « Linky TIC » et ses entités. Derrière un pont Mosquitto, faites entrer `linky_tic/<PRM>/#` et `homeassistant/+/linky_tic_<PRM>/+/config` (sens `in`).

**Accès direct à la base** pour Grafana (source de données PostgreSQL) :
1. Renseignez l'option `grafana_password`.
2. Indiquez le port 5432 dans la section Réseau.
3. Connectez Grafana avec l'utilisateur `grafana_ro` sur la base `linky_tic`.

Cet accès est en lecture seule, sur le réseau local uniquement, sans SSL.

**Comparateur d'offres de JC144** : la page Consommation › Courbe 30 min exporte un CSV `conso-courbe-30min_…` que le [comparateur](https://github.com/JC144/EDF_Simulateur_Prix) lit directement. Ne le renommez pas. Seuls les jours complets sont exportés.

**Port 8100** : accès direct à l'interface, sans l'ingress de Home Assistant et sans mot de passe tant que vous n'en choisissez pas un : la lecture seule des non-administrateurs ne s'y applique pas. Ne l'ouvrez que sur un réseau local de confiance.

**Mot de passe de l'interface** (facultatif, **Réglages › Accès**) : il protège l'accès sans Home Assistant (port 8100, Docker, Proxmox). Il n'est jamais demandé quand vous ouvrez Linky TIC depuis Home Assistant. Une connexion dure 30 jours ; changer le mot de passe déconnecte les autres navigateurs. Après 5 erreurs, il faut attendre une minute. Sans HTTPS, le mot de passe circule en clair : n'exposez pas l'interface sur Internet.

- **Capteurs YAML** : recopiez leur texte après avoir mis un mot de passe. Il contient alors une clé qui ne permet que de lire ces capteurs ; ne la partagez pas.
- **Mot de passe oublié** : dans l'add-on, choisissez-en un autre depuis Home Assistant. Avec Docker ou Proxmox, supprimez `acces.json` du dossier `/data`, puis redémarrez Linky TIC.

## Mode démo

Option `mode_demo` : l'add-on tourne sur un an de **données fictives** (PRM `00000000000000`, 9 kVA, offre EDF Tempo du catalogue), dans une base séparée `linky_tic_demo`. Votre vraie base n'est pas touchée, et rien n'est lu ni écrit dans Home Assistant. Un bandeau le rappelle en haut de l'interface. Décochez l'option et redémarrez pour retrouver vos données.

## Corriger la base

**Réglages › Données et sauvegardes**, carte « Corriger la base » : saisir le total d'un jour incomplet (installation du ZLinky, panne ; en option Base le coût suit, en HC/HP et en Tempo le jour n'a plus ni répartition ni coût ; « Retirer » rend la valeur mesurée), imposer la couleur Tempo d'un jour (ou revenir à celle du compteur), afficher puis supprimer des relevés aberrants sur une période, recalculer une période. Chaque correction est notée dans le journal et suivie du recalcul des jours concernés.

**Accès complet** : option `admin_password` et port 5432. pgAdmin ou DBeaver s'y connectent avec l'utilisateur `linky_admin` sur la base `linky_tic`, en lecture-écriture, sur le réseau local uniquement. Téléchargez la base avant toute modification.

## Sans ZLinky : Eco-Devices ou autre téléinfo

Linky TIC lit des entités de Home Assistant : elles peuvent venir d'un autre lecteur de TIC, par exemple un **Eco-Devices** de GCE avec l'[intégration ecodevices](https://github.com/Aohzan/ecodevices). Vérifié avec des capteurs simulés, pas encore avec un vrai Eco-Devices. En Tempo :

| Option | Entité de la téléinfo |
|---|---|
| `entite_easf01`, `entite_easf02` | total jour bleu HC, bleu HP |
| `entite_easf03`, `entite_easf04` | total jour blanc HC, blanc HP |
| `entite_easf05`, `entite_easf06` | total jour rouge HC, rouge HP |
| `entite_sinsts` | puissance de la téléinfo (VA), par exemple « Téléinfo 1 » |
| `prm` | vos 14 chiffres (sur la facture) |

En heures creuses, `entite_easf01` est l'index HC et `entite_easf02` l'index HP ; en base, `entite_easf01` seul. Laissez `source` sur `ha`, gardez `entite_prm` et videz les autres options `entite_…` facultatives.

Les index en Wh sont convertis automatiquement et l'historique de Home Assistant est repris. Avec un Eco-Devices, `entite_sinsts` suffit pour lire aussi, dans ses attributs, le tarif en cours (HP ou HC), la couleur du jour et celle de demain, l'option tarifaire et la puissance souscrite. `option_tarifaire` et `puissance_souscrite_kva`, si vous les remplissez, restent prioritaires. Avec une autre téléinfo, remplissez ces deux options ; sans LTARF, la couleur des jours vient des index. La couleur des jours d'avant l'installation vient aussi des index, et la courbe est calculée d'après les index. Une installation suit un seul compteur.

## Sauvegardes

La base est dans `/data/postgres`. Elle est incluse dans les sauvegardes de Home Assistant, qui peuvent aller vers Google Drive, OneDrive, Home Assistant Cloud ou un NAS en SMB ou NFS (*Paramètres › Système › Sauvegardes*). Elle survit aux mises à jour et aux réinstallations depuis une sauvegarde. La sauvegarde de l'add-on se fait **à chaud**, sans l'arrêter : la base est copiée par `pg_dump` juste avant, puis recréée depuis cette copie après une restauration. Un watchdog relance l'add-on s'il ne répond plus.

**Réglages › Données et sauvegardes**, carte « Sauvegarder la base » :
- **Télécharger la base** : un export `linky_tic_AAAAMMJJ-HHMM.sql.gz` (SQL compressé), à garder sur un PC ;
- **Restaurer** depuis ce fichier : tout ou rien, après une copie de la base actuelle dans `/data/sauvegardes/avant_restauration.sql.gz` ;
- **Sauvegardes automatiques** : jusqu'à 20 destinations, chacune avec sa fréquence et son nombre de copies. La base est exportée une fois, puis envoyée à toutes en même temps. Si l'une est en panne, les autres sont servies quand même, et elle est retentée une heure plus tard.

| Destination | Adresse à saisir |
|---|---|
| **CIFS / SMB** : Synology, OpenMediaVault, Windows… | `\\192.168.1.22\Partage\linky_tic`, avec un utilisateur et un mot de passe |
| **NFS** | `192.168.1.22:/volume1/Partage/linky_tic` |
| **HTTP / HTTPS (WebDAV)** : Nextcloud, ownCloud, Synology avec le paquet WebDAV Server | `https://nas.local:5006/Partage/linky_tic/` |
| **Disque ou dossier** : disque USB ou partage déjà ajouté dans Home Assistant | `/share/USB/linky_tic` |
| Google Drive, OneDrive | Sauvegardes de Home Assistant (*Paramètres › Système › Sauvegardes*), qui contiennent la base |

La connexion est directe : il n'y a rien à monter dans Home Assistant. Les dossiers manquants sont créés. Le bouton **Tester** écrit puis efface un petit fichier.

- **Windows** : partagez un dossier avec le droit Modifier pour votre compte, et utilisez le mot de passe du compte (pas le code PIN). Le PC doit être allumé au moment de la copie ; sinon elle est retentée chaque heure.
- **NFS** : il n'y a pas de mot de passe. Le serveur doit autoriser l'adresse IP de Home Assistant (ou du conteneur) en lecture et écriture. Si l'accès est refusé, indiquez l'UID et le GID du propriétaire du dossier ; sur un Synology, le squash « Mapper tous les utilisateurs sur admin » évite ce réglage.
- **Synology en HTTP** : l'adresse de DSM (port 5000 ou 5001) ne reçoit pas de fichiers. Utilisez le CIFS, ou installez WebDAV Server.

Les fichiers envoyés ne sont pas chiffrés : ils contiennent vos données de consommation et les identifiants enregistrés dans Linky TIC, dont ceux de ces destinations. Choisissez un dossier que vous seul pouvez lire.

## Limites connues

- Les relevés manqués pendant un arrêt de l'add-on sont rattrapés depuis l'historique de HA, dans la limite de sa rétention. Au-delà, seules les statistiques horaires des index restent disponibles : les jours restent justes, mais pas la courbe à la demi-heure.
- Le registre STGE n'est lu que s'il est publié en hexadécimal (`833AD401`).
- Sur le ZLinky, STGE, LTARF, NGTF, SMAXSN-1, PREF et DATE sont en lecture seule (non reportables) : seuls les index, SMAXSN, SINSTS et CCASN sont envoyés spontanément. La puissance max vient donc de SMAXSN, et une valeur republiée au retour du ZLinky (après « unavailable ») ne fixe pas la couleur Tempo.
