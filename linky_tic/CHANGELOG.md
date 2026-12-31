# Journal des modifications

🇫🇷 **Français** · 🇬🇧 [English](https://github.com/Marlboro62/linky-tic-addon/blob/main/linky_tic/CHANGELOG.en.md) · 🇩🇪 [Deutsch](https://github.com/Marlboro62/linky-tic-addon/blob/main/linky_tic/CHANGELOG.de.md) · 🇪🇸 [Español](https://github.com/Marlboro62/linky-tic-addon/blob/main/linky_tic/CHANGELOG.es.md) · 🇷🇺 [Русский](https://github.com/Marlboro62/linky-tic-addon/blob/main/linky_tic/CHANGELOG.ru.md) · 🇸🇦 [العربية](https://github.com/Marlboro62/linky-tic-addon/blob/main/linky_tic/CHANGELOG.ar.md)

## 2.3.0-beta12

- **Zigbee2MQTT, deux installations de Linky TIC** : si elles lisaient le ZLinky sur le même broker MQTT, elles se coupaient l'une l'autre et des mesures manquaient. Chacune a maintenant son propre nom de connexion.

## 2.3.0-beta11

- **Linky en mode historique** : la puissance max du jour est maintenant lissée sur environ 2 minutes, comme dans le compteur. Elle devient proche de celle d'Enedis ; avant, un pic bref la gonflait. Les jours déjà enregistrés ne changent pas.

## 2.3.0-beta10

- **Tarif en cours** : écrit en toutes lettres en haut de l'écran (« Toutes les heures », « Heures creuses »…) au lieu du code du compteur, comme « TH.. ».

## 2.3.0-beta9

- **Puissance instantanée figée** : si elle ne change plus alors que les kWh avancent, l'add-on le signale et conseille de reconfigurer le ZLinky.

## 2.3.0-beta8

- **Puissance max du jour** : elle restait vide quand le compteur laissait une ancienne valeur figée. Elle est maintenant estimée dans ce cas aussi.
- **Import EDF** : il comble aussi les trous de la courbe à la demi-heure (ZLinky mis à jour ou redémarré), sans toucher aux vraies mesures ni au total du jour.

## 2.3.0-beta7

- **Linky en mode historique** : le triphasé est reconnu tout seul, et la puissance max du jour est estimée d'après la puissance instantanée.
- **ZLinky v18** : en heures creuses et en Tempo, l'add-on ne pousse plus à installer cette version et signale le blocage rapporté chez LiXee.

## 2.3.0-beta6

- **Version du ZLinky** : après une mise à jour du firmware, l'add-on pouvait encore afficher l'ancienne version. Il lit maintenant aussi l'entité « Mise à jour » de Home Assistant.
- **Puissance max d'hier** : la valeur 0 d'un ZLinky tout juste installé n'est plus prise pour un maximum.

## 2.3.0-beta5

- **Solde et régularisation** : quand la période de facturation ne commence pas le 1er du mois, le coût des derniers jours est maintenant déduit. Avant, le solde était trop favorable.
- **Puissance souscrite** : une valeur envoyée en ampères (60 A en monophasé, 20 A en triphasé) est convertie en kVA.

## 2.3.0-beta4

- **Tuile « Hier »** : elle affiche bien la veille, même si la journée est incomplète, et le signale. Avant, elle montrait le dernier jour complet.
- **Total d'un jour** : une journée incomplète (installation du ZLinky, panne…) se corrige dans « Corriger la base », avec le total relevé chez Enedis. La correction peut être retirée.

## 2.3.0-beta3

- **Firmware du ZLinky** : la version installée est affichée en haut de page. Une fenêtre vous prévient quand LiXee publie une nouvelle version stable. La mise à jour se lance dans Zigbee2MQTT ou ZHA : Linky TIC ne modifie jamais votre ZLinky.

## 2.3.0-beta2

- **Déménagement** : indiquez votre date d'arrivée dans l'onglet **Consommation › Années**, « J'habite ici depuis le ». Rien n'est compté, attendu ni estimé avant ce jour. Jusqu'ici, le premier mois était estimé en entier.
- **Compteur triphasé** : la puissance instantanée lue dans Zigbee2MQTT est maintenant celle des trois phases, et non de la première. Le conseil sur la puissance souscrite n'est plus donné : le ZLinky ne fournit que le maximum de chaque phase. Vos kWh et vos coûts étaient déjà justes.

## 2.3.0-beta1

- **Historique MyElectricalData** : reprenez ses anciennes années, au total par jour, dans **Réglages › Données et sauvegardes**. Choisissez une sauvegarde de son add-on (`.tar`, non chiffrée) ou sa base (`cache.db`, `myelectricaldata.db`), ou collez une année. Une seule année peut être retirée. Vos jours mesurés ne changent jamais.
- **Aide et contact** (**Réglages**) : signaler un problème, proposer une idée ou poser une question.
- **Aucune valeur du ZLinky** : si les noms des entités ou le topic sont faux, l'interface le dit (« À configurer »).
- **Gros fichiers** : par le menu de Home Assistant, un envoi de plus de 16 Mo n'est plus refusé.
- Reprend toutes les corrections de la version stable 2.2.3.

## 2.2.0-beta32

- **Tempo et réseau** : la date est affichée à côté de « Aujourd'hui » et « Demain », et avant 6 h l'en-tête nomme le jour qui suit (« Jusqu'à 6 h … → Ven. 25 … »). Une couleur pas encore publiée indique « annoncé vers 10 h 30 ».

## 2.2.0-beta31

- **Page Appareils** : la liste déroulante range les appareils par ordre alphabétique.

## 2.2.0-beta30

- **Accueil** : les jours fériés français et leur veille sont annoncés sous le message d'accueil (« Veille de Noël », « Joyeux Noël ! »).
- **En-tête sur téléphone** : il reste sur trois lignes quand la couleur du lendemain n'est pas encore annoncée (« à venir »).

## 2.2.0-beta29

- **En-tête sur téléphone** : trois lignes alignées sur la largeur de l'écran au lieu de quatre.
- **Page Appareils sur téléphone** : les noms ne sont plus coupés au milieu d'un mot dans les périodes précédentes.

## 2.2.0-beta28

- **Graphique des appareils** : les dates s'affichent aussi au-delà de 40 jours.

## 2.2.0-beta27

- **Page Appareils réorganisée** : trois onglets (Mon contrat, Année civile, Période libre), la liste des appareils à côté du graphique, et le tableau complet à déplier.
- **Graphique des appareils** : par mois sur une longue période, puis les jours d'un mois, puis les heures d'un jour ; en kWh ou en euros.

## 2.2.0-beta26

- **Page Appareils sur téléphone** : les tableaux tiennent dans l'écran, avec une couleur Tempo par ligne.

## 2.2.0-beta25

- **Page Appareils, contrat Tempo** : le coût de chaque couleur (bleu, blanc, rouge) s'affiche sous les heures creuses et les heures pleines de chaque appareil, et un tableau donne les kWh et le coût des six tarifs pour l'appareil choisi.

## 2.2.0-beta24

- **Page Appareils, sauvegarde SQL** : en plus du téléchargement, vous pouvez l'envoyer vers vos destinations (NAS, WebDAV, disque…). Elle s'appelle maintenant `linky_tic_appareils_…`, et ces copies sont comptées à part : elles ne remplacent pas vos sauvegardes automatiques.

## 2.2.0-beta23

- **Page Appareils, période libre** : un bouton **Remettre à zéro** la fait repartir de maintenant, sans toucher à « Mon contrat » ni à « Année civile ». Rien n'est effacé : vous pouvez toujours choisir des dates, ou annuler.

## 2.2.0-beta22

- **Page Appareils** : une liste déroulante, au-dessus des graphiques, permet de passer d'un appareil à l'autre sans remonter au tableau.

## 2.2.0-beta21

- **Page Appareils plus simple** : elle ne chiffre plus que votre contrat. Pour chaque appareil, les kWh et le coût en heures creuses, en heures pleines, puis le total. La comparaison avec les autres offres reste dans **Budget**.

## 2.2.0-beta20

- **Deux compteurs par appareil** : la page **Consommation › Appareils** affiche l'un sous l'autre le compteur de votre contrat et celui de l'année civile. Ce dernier va du 1er janvier au 31 décembre et se remet à zéro tout seul chaque 1er janvier, sans rien à régler ; le bilan de l'année finie est gardé.

## 2.2.0-beta19

- **Compteur par appareil** : la page **Consommation › Appareils** peut additionner les kWh et le coût de chaque appareil depuis la date de votre choix. Le compteur se remet à zéro d'un clic, à une date prévue (le 1er janvier, par exemple) ou tous les ans à la date anniversaire de votre contrat. Rien n'est effacé dans Home Assistant, et l'affichage par période libre reste disponible.
- **Périodes précédentes** : à chaque remise à zéro, le bilan de tous les appareils est gardé dans la base de l'add-on. Une remise à zéro faite à la main peut être annulée. Le bouton **Sauvegarde SQL** télécharge toute la base, avec ces bilans et la période en cours.
- **Heures creuses et heures pleines par contrat** : pour Tempo et HC/HP, chaque appareil indique ses kWh et son coût en HC et en HP. L'offre Base, à tarif unique, garde un seul montant.

## 2.2.0-beta18

- **Total de production trop élevé** : si le compteur des panneaux passe un instant par zéro (somme de capteurs indisponibles, par exemple), Home Assistant peut compter tout son total comme une production. L'add-on écarte maintenant ces heures impossibles pour une maison et le signale dans le journal.

## 2.2.0-beta17

- **Menu Production** : la production solaire quitte le menu Logement et a son propre menu, avec quatre pages : **Résumé** (dont la répartition entre ce que vous gardez, ce que vous exportez et ce que vous achetez), **Années**, **Mois** (en kWh ou en économie) et **Jours**. Il n'apparaît que si une production est relevée.
- **Légende cliquable** : dans le graphique de production, cliquez sur « Production » ou « Export » pour cacher la série et voir l'autre à sa propre échelle.
- **Total de production** : si le compteur des panneaux chute puis retrouve sa valeur dans les trois heures, la remontée n'est plus comptée comme de la production.

## 2.2.0-beta16

- **Nouveautés invisibles après une mise à jour** : certains navigateurs ou proxys gardaient l'ancien script de l'interface avec la nouvelle page. La production solaire ou la bulle de version pouvaient alors manquer, sans message. Chaque version charge maintenant ses propres fichiers.

## 2.2.0-beta15

- **Numéro de compteur caché dans les journaux** : le PRM y est remplacé par un numéro factice, créé au hasard sur votre installation, qui commence par `00000`. Vous pouvez partager vos journaux sans le barrer. Dans **Réglages › Compteur**, le bouton **Afficher le vrai** montre votre numéro au besoin. Les capteurs et les exports gardent le vrai numéro ; les lignes de journal écrites avant cette version aussi.

## 2.2.0-beta14

- **Version en couleur**, comme dans la version stable 2.1.4 : la version est affichée dans une bulle en haut, après « En ligne », **verte** si l'add-on est à jour, **orange** s'il a une version de retard, **rouge** à partir de deux. La bêta compte les bêtas et les versions stables plus récentes.
- **Production solaire absente après un démarrage** : si la page Production était ouverte avant la connexion à Home Assistant, elle n'affichait que l'injection pendant plusieurs minutes. Elle se met maintenant à jour toute seule.
- **Page Production plus claire** : si vos panneaux n'apparaissent pas, la page dit pourquoi (connexion en cours, lecture en échec ou aucun panneau déclaré).

## 2.2.0-beta13

- **Autoconsommation solaire**, comme dans la version stable 2.1.1 : la page **Production** affiche ce que vos panneaux produisent, ce qui part sur le réseau et ce que vous consommez sur place, avec le taux d'autoconsommation, la part de vos besoins et l'économie en euros.
- **Page Appareils avec des panneaux** : un appareil alimenté par le soleil n'est plus écarté parce qu'il dépasse ce que le Linky a compté.
- **Version visible** : le numéro de version est affiché à côté du nom « Linky TIC », y compris sur la page de connexion. La version bêta porte en plus l'étiquette **BÊTA** : impossible de confondre les deux quand elles sont installées ensemble.

## 2.2.0-beta12

- **Page Appareils facultative** : elle est maintenant masquée par défaut. Pour l'afficher, activez **Page Appareils** dans la configuration de l'add-on, puis redémarrez-le.

## 2.2.0-beta11

- **Page Appareils : fini « Sans consommation » pour un appareil qui marche.** Si son compteur reste à 0, ses kWh et son coût sont estimés d'après la puissance mesurée, et marqués **≈**. Dès que le compteur avance, sa vraie valeur est reprise.
- **Appareils qui n'ont rien consommé** : la page affiche leur état, connecté ou non, allumé ou éteint, et leur puissance du moment.

## 2.2.0-beta10

- **Alerte « ZLinky muet » : fini les fausses alertes.** Elle n'est envoyée qu'après 15 minutes sans aucune valeur du compteur : un redémarrage de Home Assistant ou de Mosquitto ne la déclenche plus. L'heure affichée est maintenant celle de Paris (elle avait une ou deux heures de retard).

## 2.2.0-beta9

- **Page Appareils : une vraie consommation n'est plus écartée quand le relevé du Linky a du retard.** L'appareil est maintenant comparé aussi à la consommation de la maison pendant l'heure d'avant et l'heure d'après.

## 2.2.0-beta8

- **Nouvelle page Consommation › Appareils** : la consommation et le coût de chaque appareil suivi par Home Assistant (cumulus, prises, disjoncteurs…), jour par jour et heure par heure, en Tempo, en HC/HP et en Base. Export CSV.
- **Rien à configurer** : la page reprend les « Appareils individuels » du tableau de bord Énergie de Home Assistant, avec leur historique.
- **Faux sauts écartés** : après une coupure, une prise peut renvoyer tout son total en une heure. Une heure où un appareil dépasse la maison entière n'est pas comptée, et la page le signale.

## 2.2.0-beta7

- **Exports : toujours avec le numéro du compteur.** Si l'add-on démarrait alors que Home Assistant était arrêté, VictoriaMetrics pouvait recevoir tout l'historique sans numéro, puis une seconde fois avec. Le dernier numéro lu est maintenant gardé en mémoire.
- **Effacer et tout renvoyer** (VictoriaMetrics) retire aussi les points enregistrés sans numéro de compteur par d'anciennes versions. Si vous l'avez déjà utilisé avec la bêta 6, refaites-le une fois.

## 2.2.0-beta6

- **VictoriaMetrics : sommes justes.** Il gardait une copie des 3 derniers jours à chaque envoi, ce qui gonflait les sommes. Chaque point part maintenant une seule fois, quand il est terminé ; le total d'un jour arrive le lendemain, vers 1 h.
- **À faire une fois si vous utilisez VictoriaMetrics** : Réglages › Exports › **Effacer et tout renvoyer**, pour enlever les copies déjà enregistrées. L'effacement est définitif : les points plus anciens que l'historique de l'add-on seront perdus.
- **Couleur Tempo après un redémarrage de Home Assistant** : un ancien message du compteur, remplacé aussitôt, pouvait donner une mauvaise couleur au jour pendant quelques minutes. Il est ignoré.

## 2.2.0-beta5

- **Publication dès le démarrage** : les capteurs, les statistiques et l'export MQTT partent dès la fin du rattrapage, au lieu d'attendre 5 minutes. L'export MQTT ne part plus sous « inconnu » avant la lecture du compteur.
- **Deux Linky TIC à la fois** : si un autre add-on publie le même compteur par MQTT, par exemple la version stable et la bêta, un avertissement le signale.
- **Export qui n'envoie rien** : un export activé mais mal réglé, ou en échec, affiche un point jaune sur Réglages, avec la raison.

## 2.2.0-beta4

- **Deux menus au choix** : en haut avec des onglets, ou à gauche avec toutes les pages visibles. Le bouton est à gauche de celui du thème, et chaque navigateur garde son choix.
- **Pages réorganisées** : Accueil, Consommation, Budget, Tempo et réseau, Logement et Réglages. L'ancien onglet État est réparti dans Réglages : Compteur, Alertes, Données et sauvegardes, Accès.
- **Pages plus courtes** : longs tableaux et réglages rares à déplier, comparatif limité au départ aux 15 offres les moins chères et à la vôtre.
- **Téléphone** : les pages Bilan mensuel et Mon offre ne débordent plus.

## 2.2.0-beta3

- **Étiquette énergie : eau chaude mesurée**. Si vous connaissez la consommation réelle de votre cumulus ou de votre ballon, saisissez-la en kWh par an : elle remplace l'estimation par occupant. Le champ est facultatif.

## 2.2.0-beta2

- **Étiquette énergie : poêle à pétrole**, en chauffage principal ou d'appoint, avec la quantité en litres par an. La page rappelle qu'un vrai DPE ignore un poêle mobile et retient le chauffage installé.

## 2.2.0-beta1

- **Étiquette énergie estimée** (**Mes données › Étiquette énergie**) : une note de A à G d'après vos 12 derniers mois de consommation, votre surface, votre chauffage (électrique, pompe à chaleur, bois, gaz, fioul…) et votre eau chaude. Barème officiel du DPE, mais **ce n'est pas un DPE**.
- **Où va votre électricité** : part estimée du chauffage, de l'eau chaude et du reste, et comparaison avec les années précédentes.

## 2.2.4

- **Déménagement** : indiquez votre date d'arrivée dans l'onglet **Consommation**, « J'habite ici depuis le ». Rien n'est compté, attendu ni estimé avant ce jour. Jusqu'ici, le premier mois était estimé en entier.
- **Compteur triphasé** : la puissance instantanée lue dans Zigbee2MQTT est maintenant celle des trois phases, et non de la première. Le conseil sur la puissance souscrite n'est plus donné : le ZLinky ne fournit que le maximum de chaque phase. Vos kWh et vos coûts étaient déjà justes.

## 2.2.3

- **MyElectricalData, retirer une seule année** : dans la carte d'import, choisissez l'année à retirer, ou toutes. Utile quand la première année n'a que quelques jours. Vos jours mesurés ne changent pas.

## 2.2.2

- **MyElectricalData, depuis une sauvegarde** : choisissez directement la sauvegarde Home Assistant de l'add-on MyElectricalData (`.tar`, non chiffrée). Linky TIC y trouve seul la base, version 1 ou 2. C'était nécessaire pour la version 2 : son fichier est dans un dossier privé, qu'aucun partage ne montre.

## 2.2.1

- **MyElectricalData, toutes les années d'un coup** : choisissez le fichier de sa base, `cache.db` (version 1) ou `myelectricaldata.db` (version 2), dans **Système › État › Importer l'historique MyElectricalData**. Le fichier est lu puis effacé, et seuls les totaux par jour sont repris.
- **Coller une année** reste possible. La petite flèche de MyElectricalData ne copie rien si sa page est ouverte en `http://` : utilisez alors le fichier.
- **Gros fichiers** : par le menu de Home Assistant, un envoi de plus de 16 Mo était refusé (restauration, imports). C'est corrigé.

## 2.2.0

- **Historique MyElectricalData** : récupérez les années gardées par MyElectricalData. Copiez-y une année avec la petite flèche de sa carte, puis collez-la dans **Système › État › Importer l'historique MyElectricalData**.
- **Vos mesures ne changent jamais** : seuls les jours sans aucune mesure sont remplis, et vous pouvez tout retirer d'un clic. En option Base, le coût est calculé avec vos prix. En HC/HP et en Tempo, seul le total du jour est connu.
- **Écart signalé** : après l'import, la page compare les jours déjà mesurés avec MyElectricalData et indique les kWh en moins ou en plus.

## 2.1.7

- **Total de production trop élevé** : si le compteur des panneaux passe un instant par zéro (somme de capteurs indisponibles, par exemple), Home Assistant peut compter tout son total comme une production. L'add-on écarte maintenant ces heures impossibles pour une maison et le signale dans le journal.
- **Total de production** : si le compteur des panneaux chute puis retrouve sa valeur dans les trois heures, la remontée n'est plus comptée comme de la production.
- **Légende cliquable** : dans le graphique de production, cliquez sur « Production » ou « Export » pour cacher la série et voir l'autre à sa propre échelle.

## 2.1.6

- **Nouveautés invisibles après une mise à jour** : certains navigateurs ou proxys gardaient l'ancien script de l'interface avec la nouvelle page. La production solaire ou la bulle de version pouvaient alors manquer, sans message. Chaque version charge maintenant ses propres fichiers.

## 2.1.5

- **Numéro de compteur caché dans les journaux** : le PRM y est remplacé par un numéro factice, créé au hasard sur votre installation, qui commence par `00000`. Vous pouvez partager vos journaux sans le barrer. Dans **Système › État**, le bouton **Afficher le vrai** montre votre numéro au besoin. Les capteurs et les exports gardent le vrai numéro ; les lignes de journal écrites avant cette version aussi.

## 2.1.4

- **Production solaire absente après un démarrage** : si la page Production était ouverte avant la connexion à Home Assistant, elle n'affichait que l'injection pendant plusieurs minutes. Elle se met maintenant à jour toute seule.
- **Page Production plus claire** : si vos panneaux n'apparaissent pas, la page dit pourquoi (connexion en cours, lecture en échec ou aucun panneau déclaré).

## 2.1.3

- **Version en couleur** : la version est affichée dans une bulle en haut, après « En ligne », **verte** si l'add-on est à jour, **orange** s'il a une version de retard, **rouge** à partir de deux. Le détail est dans **Système › État**. La liste des versions est lue sur GitHub toutes les 6 heures ; sans Internet, la bulle reste grise.

## 2.1.2

- **Version visible** : le numéro de version est affiché à côté du nom « Linky TIC », y compris sur la page de connexion. La version bêta porte en plus l'étiquette **BÊTA** : impossible de confondre les deux quand elles sont installées ensemble.

## 2.1.1

- **Autoconsommation solaire** : la page Production affiche maintenant ce que vos panneaux produisent, ce qui part sur le réseau et ce que vous consommez sur place, avec le taux d'autoconsommation, la part de vos besoins et l'économie en euros. Un graphique montre chaque jour la production au-dessus de zéro et l'export en dessous.
- **Réglage** : les panneaux du tableau de bord Énergie de Home Assistant sont repris automatiquement ; sinon, indiquez leur compteur (kWh) dans la nouvelle option `entite_production`. L'export reste l'option `entite_eait`.
- **Sans contrat de vente**, la page ne réclame plus de tarif de rachat, et les petites valeurs du graphique s'affichent avec leurs décimales.

## 2.1.0

- **Mot de passe facultatif** : dans **Système › État › Accès à l'interface**, protégez l'accès sans Home Assistant (Docker, Proxmox, port 8100). Désactivé par défaut ; jamais demandé depuis Home Assistant. Avec les capteurs YAML, recopiez leur texte après l'avoir activé.
- **Rouges Tempo à venir** : nombre de jours rouges qu'il reste à placer d'ici la fin du mois et jours possibles, d'après les règles de la CRE pour l'hiver 2026-2027 (6 rouges fin décembre, 13 à 19 fin janvier…).
- **Téléphone** : l'onglet État ne déborde plus.

## 2.0.4

- **Capteurs YAML sans votre numéro de compteur** : le texte à copier ne contient plus le PRM, il peut être partagé sans risque. Si vous avez déjà collé l'ancien texte, il continue de fonctionner. En le remplaçant, les capteurs sont recréés : supprimez alors les anciens.
- **Préfixe expliqué** : avec un seul compteur, il n'y a rien à changer.

## 2.0.3

- **Journée en cours en direct** : la consommation et le coût du jour n'avançaient que par heures entières, et rien ne s'affichait avant 1 h du matin. Ils suivent maintenant chaque relevé du compteur, dans le tableau de bord, la carte Linky et MQTT.

## 2.0.2

- **Fausse alerte après minuit** : l'alerte « Jour Tempo ROUGE demain » (ou BLANC) repartait vers minuit pour le mauvais jour. Le jour Tempo change à 6 h, l'alerte en tient maintenant compte.
- **En-tête de minuit à 6 h** : « Jusqu'à 6 h » et « Ensuite » remplacent « Aujourd'hui » et « Demain », qui étaient trompeurs.

## 2.0.1

- **Import de l'historique Enedis** : le fichier Excel d'origine est accepté même quand le logo et l'en-tête décalent le tableau. Il n'est plus nécessaire de le nettoyer à la main.

## 2.0.0

**Nouvel affichage, jours rouges annoncés plus tôt, capteurs sans MQTT.** Reprend les bêtas 0.9.12. Vos réglages, votre base et vos capteurs ne changent pas.

- **Nouvel affichage**, qui remplace l'ancien : cinq menus au lieu de treize onglets, lisibles sur téléphone ; en-tête avec les couleurs Tempo, l'état de la TIC et la charge de votre abonnement ; tableau de bord avec jauge de puissance, saison Tempo et tendances. Le PRM est dans l'onglet État.
- **Pastilles d'alerte** : rouge sur Réseau (EcoWatt, jour de pointe, jour rouge, panne Enedis), jaune sur Système (TIC hors ligne, sauvegarde en échec).
- **Rouge annoncé** : dès que RTE signale un jour de pointe (PP), souvent deux jours avant, l'en-tête l'affiche et une notification part si vous les avez activées.
- **14 prochains jours Tempo** : couleur publiée, rouge annoncé, ou couleurs encore possibles d'après les règles de RTE. Les 24 et 31 décembre ne sont plus comptés comme rouges possibles.
- **Capteurs sans MQTT** (Système › Exports) : une soixantaine de capteurs écrits directement dans Home Assistant, ou une configuration YAML à coller. Rien n'est ajouté par défaut, et le mode MQTT ne change pas.
- **Corrigé : carte Linky bloquée sur un ancien jour.** Sans jour rouge, « hier » restait au jour du dernier redémarrage. Les jours manquants reviennent seuls.
- **Couleur du jour** : lue chez RTE si le compteur ne la donne pas.

## 0.9.12-beta3

Bêta : à essayer avant la version stable.

- **Carte Linky bloquée sur un ancien jour** : sans jour rouge, « hier » restait au jour du dernier redémarrage de Home Assistant. Une journée se termine maintenant même si l'index rouge ne bouge pas. Les jours manquants reviennent seuls.
- **Prochain jour rouge annoncé** : plus d'erreur dans le journal de Home Assistant à la mise à jour.

## 0.9.12-beta2

Bêta : à essayer avant la version stable. **Rouges annoncés plus tôt, capteurs sans MQTT.**

- **Rouge annoncé** : depuis novembre 2026, un jour PP est un jour rouge Tempo. Dès que RTE le signale, souvent deux jours avant, une pastille l'affiche dans l'en-tête et une notification part (« Jour ROUGE annoncé »). La couleur officielle l'emporte dès qu'elle est publiée.
- **14 prochains jours** (onglet Réseau, et 7 jours sur le tableau de bord) : couleur publiée, rouge annoncé, ou couleurs encore possibles d'après le calendrier et les quotas de RTE.
- **Capteurs sans MQTT** (onglet Exports) : une soixantaine de capteurs écrits directement dans Home Assistant, ou une configuration YAML à coller. Le mode MQTT ne change pas, et rien n'est ajouté par défaut.
- **Nouveaux capteurs** : « Jour PP après-demain » et « Prochain jour rouge annoncé ».
- **Fin de saison** : les 24 et 31 décembre ne comptent plus parmi les jours rouges possibles.

## 0.9.12-beta1

Bêta : à essayer avant la 0.9.12. **Nouvel affichage.**

- **Onglets regroupés** : cinq entrées au lieu de treize (Tableau de bord, Mes données, Contrat, Réseau, Système), avec menus déroulants. Tout tient sur un téléphone.
- **En-tête** : couleur Tempo du jour et du lendemain, état de la TIC, tarif en cours et charge par rapport à la puissance souscrite. Un seul bouton pour le thème. Le PRM est dans l'onglet État.
- **Pastilles d'alerte** : rouge sur Réseau (EcoWatt, jour de pointe, demain rouge, panne Enedis), jaune sur Système (TIC hors ligne, sauvegarde en échec).
- **Tableau de bord** : message d'accueil, jauge de puissance, saison Tempo, tendances, heures creuses rayées et ligne de moyenne sur le graphique.
- **Branche bêta** : les bêtas ne sont plus proposées à tout le monde. Cette version s'installe à côté de la version stable ; `publier_capteur` et `publier_statistiques` y sont désactivés par défaut.

## 0.9.11

**Base sauvegardée sur plusieurs NAS, Eco-Devices lu en direct, journée en cours dans la carte.** Reprend les bêtas 1 à 5.

- **Sauvegarde directe en CIFS/SMB et en NFS** (onglet État) : donnez l'adresse du dossier, `\\192.168.1.22\Partage\linky_tic` ou `192.168.1.22:/volume1/Partage/linky_tic`. Rien à monter dans Home Assistant ni sur l'hôte Proxmox.
- **Plusieurs destinations** : jusqu'à 20 (Synology, OpenMediaVault, Windows, WebDAV, disque USB…), chacune avec sa fréquence et son nombre de copies, servies en même temps. Si l'une est en panne, les autres sont servies quand même et elle est retentée une heure plus tard. L'envoi WebDAV déjà réglé est repris.
- **Messages précis** : mot de passe refusé, partage introuvable, droits insuffisants, disque plein, copie restée sur le disque local…
- **Eco-Devices** : il peut remplacer le ZLinky. Le tarif en cours, la couleur du jour et celle de demain, l'option tarifaire et la puissance souscrite sont lus dans son entité de puissance (option `entite_sinsts`). Voir la documentation.
- **PRM saisi à la main** (option `prm`, facultative), pour les sources qui ne le donnent pas.
- **Journée en cours sans MQTT** : nouveau capteur `sensor.tic_linky_<PRM>_today` (kWh depuis minuit, coût, HC/HP, couleur), mis à jour toutes les 5 minutes et lu par la carte `content-card-linky-new` 0.19.0.
- **Menu toujours invisible pour un profil non administrateur** après la mise à jour : désactivez puis réactivez « Afficher dans la barre latérale » sur la page de l'add-on, ou redémarrez Home Assistant.

## 0.9.11-beta5

Bêta : à essayer avant la 0.9.11.

- **Journée en cours sans MQTT** : nouveau capteur `sensor.tic_linky_<PRM>_today`, avec la consommation depuis minuit, son coût, le détail HC/HP et la couleur, mis à jour toutes les 5 minutes. La carte `content-card-linky-new` 0.19.0 le trouve seule.

## 0.9.11-beta4

Bêta : à essayer avant la 0.9.11.

- **PRM saisi à la main** (option `prm`, facultative) : pour les sources qui ne donnent pas le numéro du point de livraison, comme un Eco-Devices. Le capteur de la carte Linky et l'export MQTT utilisent alors ce numéro. Hors Home Assistant OS, le champ est dans l'onglet Configuration.
- **Eco-Devices** : le tarif en cours (HP ou HC), la couleur du jour et celle de demain, l'option tarifaire et la puissance souscrite sont lus dans l'entité de puissance (« Téléinfo 1 », option `entite_sinsts`). La documentation explique comment lire ses capteurs à la place du ZLinky.

## 0.9.11-beta3

Bêta : à essayer avant la 0.9.11.

- **Connexion directe en CIFS/SMB et en NFS** : donnez l'adresse du dossier, par exemple `\\192.168.1.22\Partage\linky_tic` (comme dans l'Explorateur Windows) avec un utilisateur et un mot de passe, ou `192.168.1.22:/volume1/Partage/linky_tic` en NFS. Il n'y a plus rien à monter dans Home Assistant ni sur l'hôte Proxmox, et les dossiers manquants sont créés.
- **Messages précis** : serveur éteint, mot de passe refusé, partage introuvable, droits insuffisants ou disque plein. Une adresse `http://` saisie pour un partage est refusée avec une explication.

## 0.9.11-beta2

Bêta : à essayer avant la 0.9.11.

- **Copie restée sur le disque local** : si le dossier choisi n'est pas sur un partage réseau ni sur un autre disque, la destination affiche « ⚠️ disque local » et explique comment ajouter le partage, au lieu de « à jour ». Le test, l'envoi groupé et le journal le signalent aussi.

## 0.9.11-beta1

Bêta : à essayer avant la 0.9.11. **Base sauvegardée sur plusieurs NAS, PC et hébergeurs en même temps.**

- **Plusieurs destinations** (onglet État, carte « Sauvegarder la base ») : jusqu'à 20, chacune avec son nom, sa fréquence et son nombre de copies. La base est exportée une fois, puis envoyée à toutes en même temps ; si l'une est en panne, les autres sont servies quand même et elle est retentée une heure plus tard. Bouton **Tout sauvegarder maintenant**. L'envoi WebDAV déjà réglé est repris.
- **Partage réseau ou disque** : nouveau type de destination, pour un partage CIFS/SMB ou NFS (Synology, OpenMediaVault, Windows…) ou un disque USB.
- **Montage par Home Assistant** : ajoutez le partage dans *Paramètres › Système › Stockage*, utilisation « Partage ». Il apparaît dans `/share/<nom>`, et l'interface propose les partages déjà montés. L'add-on reçoit pour cela l'accès en écriture à `/share`.
- **NAS débranché** : rien n'est copié sur le disque de Home Assistant à la place du partage ; l'échec est noté dans le journal et un nouvel essai a lieu une heure plus tard.
- **WebDAV** : une erreur 405 indique maintenant que l'adresse ou le port n'est pas un serveur WebDAV.

## 0.9.10

**Menu visible par tous les profils, en lecture seule pour les non-administrateurs.**

- **Barre latérale** : l'entrée « Linky TIC » n'apparaissait que pour les administrateurs de Home Assistant. Tous les utilisateurs la voient maintenant. Pour la masquer sur un profil, modifiez la barre latérale de ce profil.
- **Lecture seule** : un utilisateur non administrateur consulte la consommation, les coûts, la courbe, le contrat, le comparatif et le réseau. Les onglets Exports et État et toutes les saisies sont masqués, et l'add-on refuse aussi ses modifications. Une pastille « Lecture seule » le signale.
- **Inchangé** : accès complet pour les administrateurs, par le port direct 8100 (sans mot de passe, désactivé par défaut) et hors Home Assistant OS.

## 0.9.9

Corrections de l'interface.

- **« — » au lieu de « -1,0 »** : sur une installation neuve, la tuile « HC / HP hier » du tableau de bord affichait « -1,0 / -1,0 kWh » tant qu'aucune journée n'était relevée. Elle affiche maintenant « — », comme les autres tuiles sans donnée.
- **Configuration à la première ouverture** (hors Home Assistant OS, par exemple en conteneur Proxmox) : tant que Linky TIC n'est pas configuré, l'interface s'ouvre sur l'onglet Configuration, et non plus sur le tableau de bord.

## 0.9.8

Reprend la 0.9.8-beta1, essayée sur une vraie installation (période de facturation au 13/10).

- **Période de facturation au jour exact** (onglet Par mois) : une période qui commence le 13/10 ne compte plus les jours du 1er au 12 octobre, qui appartiennent à la facture précédente. Le premier mois ne compte que ses jours de la période, et les derniers jours (du 1er au 12/10 de l'année suivante) forment une dernière ligne, sans mensualité. La consommation et le coût affichés correspondent désormais à ceux du détail de la facture.
- **Régularisation estimée selon la saison** : chaque mois à venir est estimé au coût du même mois l'année précédente, s'il est connu en entier, au lieu de la moyenne des mois déjà passés (qui surestimait l'été après un début de période en hiver). Sans historique, le coût moyen par jour des mois connus est utilisé. L'estimation de chaque mois à venir s'affiche dans le tableau, et l'entité MQTT « Régularisation estimée » suit le même calcul.

## 0.9.8-beta1

Bêta : à essayer avant la 0.9.8.

- **Période de facturation au jour exact** (onglet Par mois) : une période qui commence le 13/10 ne compte plus les jours du 1er au 12 octobre, qui appartiennent à la facture précédente. Le premier mois ne compte que ses jours de la période, et les derniers jours (du 1er au 12/10 de l'année suivante) forment une dernière ligne, sans mensualité. La consommation et le coût affichés correspondent désormais à ceux du détail de la facture.
- **Régularisation estimée selon la saison** : chaque mois à venir est estimé au coût du même mois l'année précédente, s'il est connu en entier, au lieu de la moyenne des mois déjà passés (qui surestimait l'été après un début de période en hiver). Sans historique, le coût moyen par jour des mois connus est utilisé. L'estimation de chaque mois à venir s'affiche dans le tableau, et l'entité MQTT « Régularisation estimée » suit le même calcul.

## 0.9.7

- **Par mois** :
  - « Mensualités prélevées » ne compte plus les mois sans prélèvement (0 €) ;
  - « Coût réel » devient « Coût de la période », qui précise que le mois en cours y est extrapolé à tout le mois ;
  - « Régularisation estimée » n'apparaît que s'il reste des mois à venir dans la période (sinon elle répétait le solde) ;
  - plus de trait de mensualité à 0 € dans le graphique ;
  - statut « Normal » en gris, pour ne plus le confondre avec « Économie » (vert) ;
  - un abonnement non saisi avec la mensualité s'affiche « — » (c'est celui de l'offre qui compte).
- Barre d'onglets resserrée sur les écrans moyens : elle tient sur une ligne vers 1 000 px de large.

## 0.9.6

- **Installation et mises à jour plus rapides** : Home Assistant télécharge l'image prête à l'emploi depuis ghcr.io (amd64 et aarch64), au lieu de la construire sur votre machine. Les versions des dépendances sont figées : l'image est celle qui a été testée.
- **Profil AppArmor** : l'add-on ne peut écrire que dans ses propres données (`/data`) et ses dossiers temporaires, et n'exécute que les programmes de son image. Meilleure note de sécurité dans Home Assistant.
- La surveillance de l'add-on passe par le `HEALTHCHECK` de l'image (même vérification `/api/sante` de l'interface et de la base) au lieu de l'ancienne option `watchdog` : le Supervisor relance toujours l'add-on s'il ne répond plus.
- Options de l'add-on traduites en anglais dans Home Assistant.

## 0.9.5

- **Correction** : les options `grafana_password`, `admin_password` et `mode_demo` étaient ignorées, car `jq`, qui les lit au démarrage, manquait dans l'image. L'accès PostgreSQL pour Grafana (`grafana_ro`), l'accès complet (`linky_admin`) et le mode démo fonctionnent de nouveau. Le journal affiche « Accès Grafana activé » quand le mot de passe est pris en compte.
- La construction vérifie désormais la présence de `jq` dans l'image.

## 0.9.4

- Textes, documentation et catalogue livré réécrits ; catalogue des offres à jour (grilles Enercoop « FlexiWatt Nuit & Week-end » en `HC_NUIT_WEEKEND`). Aucun changement de fonctionnement.
- Le capteur de la carte content-card-linky-new est servi par la route `api/capteur` de l'interface.

## 0.9.3

- **Corriger la base** : l'index d'injection **EAIT** (production) se corrige comme les autres index (signalé sur le forum HACF) ; la production est recalculée aussitôt. Utile pour retirer d'anciens relevés en Wh, enregistrés avant la conversion automatique de la 0.9.2.
- Les index de la liste sont nommés selon l'option du compteur : « EASF01 Base », « EASF01 HC » / « EASF02 HP », ou les six postes Tempo.

## 0.9.2

- **Unités des entités converties automatiquement** (signalé sur le forum HACF) : un ZLinky dont les index sont publiés en **Wh** (ou MWh), ou les puissances en **kVA** / **kW**, n'a plus besoin d'être repassé en kWh et VA. L'unité de chaque entité est lue (état initial et chaque nouvel état) et la valeur convertie ; l'historique lu dans Home Assistant prend l'unité actuelle de l'entité, et ses statistiques sont demandées directement en kWh. Avant, des index en Wh étaient pris pour des kWh (valeurs 1 000 fois trop grandes) et un changement d'unité créait un saut énorme sur un seul jour.

## 0.9.1

- **Couleur Tempo des jours** : l'horloge du compteur est en avance de quelques secondes sur celle de Home Assistant ; la valeur STGE du nouveau jour Tempo, datée de 5 h 59, était rangée la veille et y remplaçait la couleur (un dimanche affiché « Rouge », par exemple). Corrigé :
  - une valeur lue entre 5 h 50 et 6 h 10 ne fixe plus la couleur ;
  - chaque jour prend la couleur **la plus souvent lue** sur le compteur (couleur du jour, sinon annoncée la veille, sinon LTARF) : une ancienne valeur republiée par Home Assistant (la nuit, au retour du ZLinky) ne l'emporte plus. Ce vote est refait à chaque cycle sur les derniers jours.
  - Au premier démarrage, les couleurs lues sur le compteur sont **recalculées une fois sur tout l'historique**, puis les jours recalculés. Les corrections manuelles restent prioritaires. Les coûts n'étaient pas touchés (ils viennent des index).

## 0.9.0

- **Import de l'historique Enedis** (demande sur le forum HACF) : pour les non-clients EDF, les données journalières téléchargées sur le site d'Enedis (`.xlsx` lu directement, ou onglet enregistré en CSV) sont importées depuis **État › Importer l'historique Enedis**.
  - Valeurs en kWh ou en Wh, consommations ou index cumulés, dates Excel : tout est reconnu ; un fichier annoncé « index » mais qui contient des consommations journalières est lu comme tel.
  - La consommation est reprise en option base ; la production injectée, dans toutes les options. L'index est reconstitué à rebours depuis le premier relevé du ZLinky (ou de l'import EDF), qui n'est jamais remplacé.
- **Production solaire et rachat EDF OA** (demande sur le forum HACF) : nouvel onglet **☀️ Production**, affiché dès que le compteur publie l'index d'injection (EAIT).
  - Production par jour, par mois et par année de contrat, graphique des 30 derniers jours.
  - **Contrat de rachat** : date de mise en service et tarifs datés (révisés chaque année) ; revenu de chaque jour au tarif en vigueur.
  - Export MQTT et découverte : production aujourd'hui, hier, ce mois et sur l'année de contrat, revenu du mois et de l'année, **tarif de rachat** (prix de revente pour le tableau de bord Énergie).
  - Calcul à partir des maximums horaires de l'index, faits par PostgreSQL : rapide même avec des milliers de relevés par jour.
- Démo locale : `LINKY_TIC_DEMO_SOLAIRE=1` ajoute des panneaux solaires fictifs et un contrat de rachat.

## 0.8.2

- **Tableau de bord** : deux tuiles pour la journée en cours, **Aujourd'hui** (kWh depuis minuit, coût, heure du calcul) et **HC / HP aujourd'hui** (couleur du jour et tarif en cours ; masquée en option base).
- **En direct** : à l'ouverture du tableau de bord, la journée en cours est recalculée (au plus une fois par minute, en plus du cycle de 5 minutes), et les tuiles et le graphique s'actualisent chaque minute tant qu'il est affiché.
- Tuiles plus compactes : les neuf tiennent sur une ligne sur un écran large, la valeur ne passe plus à la ligne.

## 0.8.1

- **Puissance max** : la barre d'un pic relevé avant 6 h prend la couleur Tempo de la veille (le jour Tempo va de 6 h à 6 h), et non plus celle du jour qui commence à 6 h (signalé sur le forum HACF). L'infobulle indique la couleur du jour au moment du pic.

## 0.8.0

- **Options base et heures creuses (HC/HP)** : Linky TIC n'est plus réservé aux compteurs en option Tempo (demande sur le forum HACF).
  - L'option est **lue sur le compteur** (NGTF : `BASE`, `H PLEINE/CREUSE`, `TEMPO`), ou forcée par la nouvelle option `option_tarifaire` (aussi dans l'onglet Configuration hors Home Assistant OS). Un changement d'option relance le calcul de l'historique.
  - Index lus selon l'option : EASF01 en base ; EASF01 (HC) et EASF02 (HP) en heures creuses ; les six index en Tempo.
  - Hors Tempo, aucune couleur de jour : les écrans affichent **Base**, ou **HC** et **HP**, sans colonnes ni légendes Bleu / Blanc / Rouge ; les pastilles de couleur du bandeau sont masquées.
  - **Contrat** : les offres **Base** ou **HC/HP** du catalogue s'appliquent selon l'option (historique des grilles compris) ; la saisie manuelle demande un prix (base) ou deux (HC et HP).
  - **Comparatif** : la grille saisie à la main est chiffrée dans l'option du compteur.
  - **Statistiques Énergie** : `linky_tic:conso_base` / `cout_base`, ou `conso_hc`, `conso_hp`… hors Tempo.
  - **Export MQTT et découverte** : entités **Index Base**, **Index HC** / **Index HP**, **Prix Base** ou **Prix HC** / **Prix HP** ; les prix Blanc et Rouge et la couleur d'hier ne sont plus publiés hors Tempo.
  - Import des fichiers EDF hors Tempo : la courbe est reprise (heures creuses de 22 h à 6 h).
- Démo locale : `LINKY_TIC_DEMO_OPTION=BASE` ou `HC` pour un compteur fictif dans une autre option.
- Interface : l'onglet ouvert par un lien direct attend l'état de Linky TIC (option du compteur) avant de s'afficher.

## 0.7.1

- **Prix Tempo dans l'export MQTT** (demande sur le forum HACF) : nouveau topic `prix` avec la grille en vigueur, `BLEU`, `BLANC` et `ROUGE` × `HC` et `HP` en €/kWh TTC, et l'abonnement mensuel. Ces valeurs suivent l'offre choisie dans **Contrat**, que le catalogue des offres tient à jour (ou vos prix saisis).
  - Découverte Home Assistant : 6 entités **Prix bleu HC** … **Prix rouge HP** (EUR/kWh) et **Abonnement mensuel** ; la première porte toute la grille en attributs.
  - Lecteur de messages MQTT : catégorie « Prix ».

## 0.7.0

- **Onglet Configuration hors Home Assistant OS** (conteneur LXC [linky-tic-proxmox](https://github.com/Marlboro62/linky-tic-proxmox)…) : la source du ZLinky (Zigbee2MQTT : broker, port, topic, identifiants, TLS ; ou entités de Home Assistant) et Home Assistant (adresse et jeton longue durée, facultatifs avec Zigbee2MQTT) se règlent dans l'interface.
  - À la première ouverture, l'onglet s'ouvre d'office : tant que rien n'est réglé, Linky TIC attend sans se connecter.
  - Boutons **Tester le broker** (attend un message du ZLinky sur le topic) et **Tester Home Assistant**.
  - **Enregistrer et redémarrer** écrit les réglages dans le fichier d'options et relance Linky TIC (systemd) ; les secrets ne sont jamais renvoyés à l'interface.
- Hors Home Assistant OS, la case « Broker de Home Assistant » de l'export MQTT est désactivée (pas de Supervisor).
- Dans l'add-on, rien ne change : les réglages restent dans l'onglet Configuration de Home Assistant, et l'onglet de l'interface n'apparaît pas.

## 0.6.0

- **Source Zigbee2MQTT** (option `source: mqtt`) : le ZLinky est lu **directement dans le topic de Zigbee2MQTT** (`zigbee2mqtt/Lixee` par défaut, broker et identifiants en options), sans passer par Home Assistant. Utile quand Zigbee2MQTT tourne sur un autre serveur, et pour l'installation en conteneur LXC ([linky-tic-proxmox](https://github.com/Marlboro62/linky-tic-proxmox)).
  - Clés du convertisseur LiXee reprises : index `current_tier1…6_summ_delivered` (EASF01 à 06), `current_summ_delivered` (EAST), `current_price` (LTARF), `current_tarif` (NGTF), `status_register` (STGE), `apparent_power` (SINSTS), `active_power` (CCASN), `active_power_max` et `drawn_v_a_max_n1` (SMAXSN), `available_power` (PREF), `site_id` (PRM).
  - Seules les valeurs qui changent sont enregistrées (Zigbee2MQTT republie tout le message).
  - Home Assistant devient **facultatif** : sans jeton, les entités arrivent par l'export MQTT avec découverte ; avec Home Assistant, le capteur, les statistiques Énergie et les notifications restent disponibles.
  - Onglet État : source utilisée et état du broker. Reconnexion automatique au broker.
- La source par défaut reste `ha` : rien ne change pour une installation existante.

## 0.5.1

- **Mode démo** : la TIC n'est plus affichée « hors ligne » au bout de 15 minutes. Le ZLinky fictif n'envoie rien en continu ; il est maintenant toujours considéré en ligne (onglet État, entité MQTT « TIC en ligne », alerte « ZLinky muet »).
- **Démo en ligne** sur GitHub Pages : https://marlboro62.github.io/linky-tic-addon/demo/ (instantané figé, actions désactivées).

## 0.5.0

Première version stable et publique. Elle reprend tout le travail des bêtas 0.4.0-beta1 à beta33 (détail ci-dessous) :
- consommation par jour, HC/HP par couleur Tempo, coûts avec grilles datées, puissance max et courbe 30 min, **à partir de la seule TIC** du ZLinky, avec l'historique d'avant le ZLinky (archive EDF) ;
- mensualités, solde et régularisation estimée, détail de la facture, **comparatif de toutes les offres** du catalogue collectif ;
- **onglet Réseau** : Tempo et fin de saison, EJP, jours PP, EcoWatt, intensité carbone, services Enedis, sans compte ;
- **notifications** Home Assistant, **analyse de la puissance souscrite**, **export MQTT** avec découverte Home Assistant (une soixantaine d'entités, dont le prix du kWh en cours), InfluxDB et VictoriaMetrics, tableau de bord **Grafana** ;
- sauvegarde Home Assistant **à chaud**, watchdog, export et restauration de la base, envoi WebDAV, **mode démo**.

Autres changements de cette version :
- **Mode démo** : la carte Tempo de l'onglet Réseau est calculée sur le calendrier fictif.
- **Corrigé** : ouvrir ou recharger la page directement sur l'onglet Comparatif affichait « Cannot access 'CP' before initialization » ; l'onglet initial est maintenant ouvert une fois tout le script chargé.
- **Corrigé** : à l'ouverture sur un onglet (lien `#etat`…), le navigateur faisait défiler la page jusqu'à la section du même nom. Les liens d'onglets sont maintenant de la forme `#/etat` ; les anciens restent reconnus.
- Dépôt public : installation sans jeton, bouton « Ajouter le dépôt », captures de la démo dans le README, licence MIT.

## 0.4.0-beta33

- **Fin de saison Tempo** (onglet Réseau, carte Tempo) : jours rouges restants face aux jours ouvrés où ils peuvent encore tomber (du lundi au vendredi, hors jours fériés, jusqu'au 31 mars), soit la part des jours ouvrés à venir qui seront rouges et le nombre moyen par semaine ; même calcul pour les blancs (hors dimanches, jusqu'au 31 août). Entité MQTT « Jours ouvrés à venir en rouge » (%).
- **Taille de la base** (onglet État) : taille totale, plus grosses tables et relevés ajoutés sur 30 jours. Les relevés bruts ne sont pas réduits : ils servent au recalcul de tout l'historique quand une grille de prix change, et ils ne prennent que quelques dizaines de Mo.

## 0.4.0-beta32

- **Prix du kWh en cours** (MQTT, €/kWh TTC) : prix de la couleur et de l'heure en cours d'après votre grille. À choisir dans le tableau de bord Énergie comme « entité avec le prix actuel », pour chiffrer aussi la consommation de chaque appareil suivi.
- **Découverte MQTT renvoyée seulement si elle change** (ou si le broker change), et au moins une fois par heure ; toujours renvoyée avec « Publier maintenant ». Moins de trafic, notamment à travers un pont Mosquitto.
- **Calcul partagé** : l'export MQTT et les notifications utilisent le même contenu, calculé une fois par cycle de 5 minutes.
- **Alerte mensualité** : seulement à partir de 7 jours de données dans le mois (en début de mois, un seul jour rouge gonflait l'estimation).

## 0.4.0-beta31

- **Onglet Réseau réorganisé** : bandeau de synthèse « Aujourd'hui / Demain » en haut (Tempo, EJP, jour PP, EcoWatt, carbone) ; grille ordonnée : Tempo, EJP et EcoWatt, puis les jours PP en double largeur (règles à droite) à côté de l'intensité carbone, puis l'état des services Enedis sur toute la largeur. Plus de grands vides entre les cartes ; 2 colonnes puis 1 sur les écrans plus étroits.
- **EcoWatt** : jours dans l'ordre chronologique, à partir d'aujourd'hui.

## 0.4.0-beta30

- **Jours EJP** (MQTT) : « Oui » / « Non » au lieu de « Activé » / « Désactivé » (capteurs au lieu de capteurs binaires ; les anciens sont retirés automatiquement de Home Assistant). Valeur inconnue tant que le calendrier EDF n'est pas lu.
- **Statut de la mensualité** (MQTT) : « Économie », « Normal » ou « Dépassement » au lieu de la valeur brute.

## 0.4.0-beta29

- **Notifications Home Assistant** (onglet État) : jour Tempo rouge (ou blanc) demain, jour PP ou EJP demain, EcoWatt orange ou rouge, mensualité dépassée, puissance proche de la limite (maximum du jour, seuil réglable), ZLinky muet. Chaque alerte n'est envoyée qu'une fois ; service au choix : notification persistante ou `notify.*` (application mobile). Bouton « Envoyer un test ».
- **Puissance souscrite** (onglet Puissance) : maximum sur un an, 95e centile, jours au-dessus de 90 % et de 100 %, conseil (garder, baisser, monter d'un cran) et écart d'abonnement annuel d'après le catalogue de votre offre.
- **MQTT** : taux de charge, solde des mensualités et régularisation estimée (suivant le début de période de l'onglet Consommation, désormais gardé aussi par l'add-on), conseil et jours proches de la puissance souscrite, puissance max sur un an. En Tempo, index nommés « Index HC Bleu »… et activés ; index d'injection (EAIT) publié si présent.
- **Comparatif** : heures creuses du distributeur **lues sur le compteur** (index distributeur du STGE, 30 derniers jours), utilisées par défaut et proposées à côté de la saisie.
- **Grafana** : tableau de bord prêt à importer (`grafana/linky-tic.json`), requêtes vérifiées sur le vrai schéma dans les tests.
- **Onglet État** : taux de charge, index d'injection (EAIT) s'il existe, et bits « pointe mobile » du STGE expliqués : en Tempo, le compteur y reporte la couleur du jour (PM0 bleu, PM1 blanc, PM2 rouge) et, en préavis, celle du lendemain.

## 0.4.0-beta28

- **Sauvegarde de Home Assistant à chaud** : l'add-on ne s'arrête plus pendant les sauvegardes. Juste avant, la base est copiée par `pg_dump` dans `/data/sauvegarde_ha` (copie cohérente), et les fichiers de PostgreSQL sont exclus de la sauvegarde. Après une restauration, la base est recréée depuis cette copie au démarrage. Une copie restée en place sur un système en marche est simplement supprimée, sans toucher à la base.
- **Watchdog** : route `/api/sante` (interface et base) ; le Supervisor relance l'add-on s'il ne répond plus.
- **TIC en ligne** : l'add-on suit la dernière valeur reçue du ZLinky. Hors ligne si rien depuis 15 minutes ou si le ZLinky est indisponible dans Home Assistant : onglet État, et entités MQTT « TIC en ligne » et « Dernière valeur du ZLinky » (diagnostic).
- **CI** : syntaxe de l'interface (JavaScript) et des scripts shell vérifiée, et essai complet de la sauvegarde à chaud dans l'image (copie, restauration, copie oubliée).

## 0.4.0-beta27

- **EcoWatt sans compte : prévision de J à J+3** lue comme le fait le site monecowatt.fr de RTE (fichier public du signal), au lieu des seuls jours passés d'ODRÉ, qui s'arrêtent à la veille.
  - Même lecture que le site : niveau du jour et créneaux heure par heure ; un fichier ancien est décalé et les jours sans signal publié sont « pas d'alerte » (affichés « par défaut » dans l'onglet Réseau).
  - Les jours passés restent ceux d'ODRÉ ; sans monecowatt.fr, retour à ODRÉ seul. La clé de l'API RTE reste prioritaire si elle est saisie.
  - Entités « EcoWatt aujourd'hui » et « EcoWatt demain » : Production décarbonée, Pas d'alerte, Système électrique tendu ou très tendu.

## 0.4.0-beta26

- **Découverte MQTT Home Assistant** (carte MQTT, cochée par défaut) : Home Assistant crée l'appareil « Linky TIC » et une cinquantaine d'entités à partir des messages de l'export : puissance, couleurs Tempo, index, consommation et coût (jour, veille, semaine, mois, année), facture estimée du mois et écart avec la mensualité, jours Tempo, EJP et PP restants, EcoWatt, intensité carbone, API Enedis, rang de l'offre et économie possible, version et dernière publication.
  - Configurations sous `homeassistant/<composant>/linky_tic_<PRM>/<entité>/config` (préfixe réglable), toujours conservées ; décocher la case les efface.
  - Disponibilité suivie par le topic `etat`. Les index EASF01 à EASF06 sont désactivés par défaut.
  - Nouveaux champs dans les messages : `aujourdhui` et `demain` pour les jours PP et EcoWatt, `economie` dans le comparatif.
  - Avec un broker externe, la carte affiche les lignes à ajouter au `bridge.conf` d'un pont Mosquitto.

## 0.4.0-beta25

- **Statistiques Énergie** : pour les statistiques de coût (€), la métadonnée `unit_class` est désormais envoyée explicitement, avec la valeur `null`. Elle était omise, ce qui provoquait dans Home Assistant l'avertissement « recorder/import_statistics called without specifying unit_class in metadata » à chaque import (plus de 1 200 fois) ; ces imports auraient été refusés à partir de HA 2026.11.

## 0.4.0-beta24

- **Export MQTT** (onglet Exports) : toutes les informations sont publiées en JSON, en messages conservés, sous `linky_tic/<PRM>/`.
  - **Contenu** : état, valeurs instantanées, consommation (aujourd'hui, hier, semaine, mois, année, 7 derniers jours), bilan mensuel, signaux du réseau (Tempo, EJP, jours PP, EcoWatt, carbone, Enedis) et comparatif des offres.
  - **Broker** : celui de Home Assistant (Mosquitto) par défaut, avec les identifiants fournis par le Supervisor (`services: mqtt:want`), ou n'importe quel broker (hôte, port, identifiants, TLS).
  - **Réglages** : préfixe, QoS, retain et fréquence.
  - **Boutons** Tester la connexion et Publier maintenant. La carte **Messages MQTT** relit le broker et affiche les messages par catégorie.
  - Le dernier message part en QoS 1 avec accusé de réception : aucun message en QoS 0 n'est perdu à la déconnexion.
- Cases à cocher des formulaires alignées avec leur texte (MQTT, WebDAV).
- La démo sur PC fonctionne sous Windows avec l'export MQTT (boucle « selector ») ; les commandes `pg_dump` et `psql` tournent dans un fil séparé.

## 0.4.0-beta23

- **Jours PP (périodes de pointe)** dans l'onglet Réseau : signaux PP du mécanisme de capacité, lus sur l'API publique de RTE (services-rte.fr, sans compte).
  - **Aujourd'hui, demain et après-demain** : jour PP, non-PP, en attente de publication, ou hors période.
  - **Bandeau « prochaine annonce »** : un jour PP est annoncé en J-2 à midi ou en J-1 à 9 h 30, un jour non-PP la veille à 19 h.
  - **Compteurs** : jours signalés sur 22 et restants, dont 6 avant le 31 décembre.
  - **Dates de la saison** (1er novembre → 31 mars) et date de la dernière publication RTE.
  - **Règles en clair** : jours ouvrés seulement ; jamais les week-ends, jours fériés, 24 et 31 décembre ; annonce dès J-3 si EcoWatt est orange ou rouge ; un jour PP n'est jamais annulé.

## 0.4.0-beta22

- **Onglet Réseau** : cinq cartes, lues directement aux sources publiques, sans compte ni intégration Home Assistant.
  - **Tempo** (RTE) : aujourd'hui, demain, jours utilisés et restants de la saison.
  - **EJP** (EDF) : aujourd'hui, demain, jours tirés et restants, derniers jours EJP.
  - **EcoWatt** (RTE) : signal heure par heure. Les jours passés viennent de l'open data ; la prévision des 4 prochains jours demande une clé RTE facultative (option `rte_ecowatt_cle`).
  - **Intensité carbone** (RTE éCO2mix) : gCO₂eq/kWh, part fossile, plus bas et plus haut sur 24 h, courbe horaire, CO₂ de la maison du jour.
  - **État des services Enedis** (DataHub) : les API Data Connect de production.
- **Comparatif** : les offres EJP sont chiffrées sur les **vrais jours EJP** du calendrier EDF, et ne sont plus marquées ≈.
- Options `signaux` et `rte_ecowatt_cle`.

## 0.4.0-beta21

- **Interface plus large** : la page utilise jusqu'à 1 920 px de large (contre 1 280 px), comme la barre de navigation. Le tableau du comparatif tient en entier sur un écran large, et les noms d'offres longs passent à la ligne.
- **Comparatif** : dans la tuile « La moins chère », l'écart est sur sa propre ligne (« … sur la période, soit … par mois »). Le double « · · » a disparu.

## 0.4.0-beta20

- **Consommation par année et par période de contrat, ensemble** : les cartes par année civile (1er janvier → 31 décembre) restent affichées, et une seconde série de cartes suit la **date du contrat** (« Début du contrat », par exemple 13/10). Chaque période repart à cette date, comme les factures et l'échéancier. Les deux séries sont comparées à la même période N-1, en kWh ou en €. Les analyses de la page (répartition, comparaisons mensuelles) et la page Par mois suivent la période de contrat.

## 0.4.0-beta19

- **Comparatif des offres** (nouvel onglet) : votre consommation réelle de la période (12 derniers mois par défaut), demi-heure par demi-heure, chiffrée au prix actuel de chaque offre du catalogue pour votre puissance, abonnement compris.
  - **Classement** de la moins chère à la plus chère. **Votre offre** (catalogue ou grille saisie) est surlignée à son rang.
  - **Écart** avec votre offre sur la période et **par mensualité**. Le tableau de bord donne aussi la mensualité estimée avec l'offre la moins chère.
  - **Tous les types d'offres** sont chiffrés : Base, HC/HP, Tempo, EJP, Base Week-end, HC Week-end, HC Nuit & Week-end, Saisonnier, Flex.
  - **Filtre par type** d'offre.
  - **Heures creuses** des offres HC/HP réglables (plages de votre point de livraison).
  - **Approximations** marquées ≈ : jours EJP, Flex et de pointe pris égaux aux jours rouges Tempo.

## 0.4.0-beta18

- **Mode démo** : un an de données fictives et crédibles (calendrier Tempo de chaque saison, foyer de 9 kVA chauffé à l'électricité, offre EDF Tempo, mensualités), passées par le même moteur que l'import EDF.
  - Dans l'add-on : option `mode_demo`, avec une base séparée `linky_tic_demo`. Rien n'est lu ni écrit dans Home Assistant, et un bandeau « Mode démo » s'affiche.
  - Sur un PC : `python -m linky_tic.demo`, avec un PostgreSQL portable dans un dossier temporaire, sur http://localhost:8099.
- **Corriger la base** (onglet État) :
  - imposer la couleur Tempo d'un jour, prioritaire sur le compteur et réversible ;
  - afficher puis supprimer les relevés d'une période ;
  - recalculer une période.
  Chaque correction est journalisée et suivie d'un recalcul.
- **Accès complet** à la base : option `admin_password` (utilisateur `linky_admin`, lecture-écriture, port 5432) pour pgAdmin ou DBeaver.
- **Sauvegarder la base** (onglet État) :
  - téléchargement d'un export `linky_tic_….sql.gz` (`pg_dump`) ;
  - restauration depuis ce fichier, tout ou rien, après une copie de la base actuelle ;
  - envoi automatique par **WebDAV** (Synology, Nextcloud, ownCloud…), avec réglage de la fréquence et rotation des copies.

## 0.4.0-beta17

- **README complet** : présentation et avantages, prérequis (Zigbee2MQTT ou ZHA), installation, options, premiers pas, prix et factures, couleurs Tempo, historique EDF, exports InfluxDB, VictoriaMetrics, Grafana et JC144, sauvegardes, limites, développement.
- **Documentation de l'add-on** (onglet Documentation) mise à jour : couleur de demain par RTE, thème, saisie des prix HT d'une facture, détail de la facture, options `url_catalogue`, `rte_tempo`, `grafana_password` et `debug`.
- Description de l'add-on réécrite.

## 0.4.0-beta16

- **Couleur de demain lue directement chez RTE**, sans dépendre d'une autre intégration : l'add-on interroge l'open data public de RTE (`tempoLight`, la source de la page « Calendrier Tempo » de services-rte.com, sans compte ni clé), toutes les 15 min de 10 h à minuit tant que la couleur n'est pas publiée, sinon toutes les heures. Option « Couleur de demain publiée par RTE » (activée par défaut).
- L'option « Couleur de demain annoncée par RTE » de la beta15 (entité d'une autre intégration) est retirée.
- **Plus aucune dépendance à une autre intégration** : l'option « Préfixe des entités de prix Tempo », qui préremplissait la grille au premier démarrage avec des entités de prix externes, est retirée. Au premier démarrage, le journal invite à choisir son offre dans Contrat → Mon offre.
- Entre minuit et 6 h, « demain » désigne bien le jour Tempo qui commence à 6 h.
- **Nouveau thème « glossy vert »**, sombre et clair, à la place de l'ancien thème bleu : cartes vitrées à reflet vert, boutons verts brillants, heures creuses en vert et heures pleines en ambre. Choix en haut à droite : **Auto** (suit le mode sombre ou clair de Home Assistant), **Sombre** ou **Clair**, mémorisé dans le navigateur.

## 0.4.0-beta15

- **Couleur de demain dès l'annonce de RTE** : le compteur ne reçoit la couleur du lendemain d'Enedis qu'à 20 h (et parfois pas du tout). La nouvelle option « Couleur de demain annoncée par RTE » (une entité de couleur Tempo du lendemain) la fournit dès 10 h 40 environ, affichée « Blanc (annonce RTE) ». Celle du compteur reste prioritaire dès qu'elle arrive. L'annonce n'est retenue que si l'entité a été mise à jour le jour même, et de 6 h à minuit.

## 0.4.0-beta14

- **Saisie des prix d'une facture** (onglet Contrat, « Saisie manuelle d'une grille ») :
  - chaque grille datée peut porter les six prix du kWh, l'**abonnement mensuel**, ou les deux (par exemple un changement d'abonnement seul) ;
  - **prix HT, comme sur la facture** : l'add-on ajoute l'accise et la TVA en vigueur à la date de début, et la CTA mensuelle à l'abonnement. Il affiche les prix TTC retenus ;
  - la liste des grilles montre l'abonnement de chacune ; « Reprendre » le recopie, « Supprimer » retire la grille et son abonnement.
- **Abonnement au prorata des jours** quand il change en cours de mois (Par mois, détail de facturation).
- **Taux de taxes historiques** préremplis : accise de 0,1 c€/kWh (2022) à 3,085 c€/kWh (février 2026), et TVA de l'abonnement à 5,5 % jusqu'au 31 juillet 2025. Les coûts calculés depuis des prix HT et le détail des taxes sont justes sur tout l'historique.

## 0.4.0-beta13

- **Icône et logo** de l'add-on (`icon.png`, `logo.png`), affichés dans la boutique et la page de l'add-on sous HAOS.

## 0.4.0-beta12

- **Import de l'historique EDF** (onglet État) : on y dépose l'archive « Télécharger mes données » de l'espace client EDF (`mes-donnees-elec-….zip`) telle quelle, ou ses CSV. Elle contient jusqu'à 3 ans d'historique, d'avant le ZLinky.
  - **Courbe** : la courbe Enedis à la demi-heure reconstruit les index Tempo, demi-heure par demi-heure. La couleur de chaque jour vient des index EDF, et les heures creuses sont celles de Tempo (22 h – 6 h).
  - **Avant la courbe** (EDF n'en fournit que 2 ans), un relevé par jour tiré des index EDF, précis au kWh.
  - **Jours où la courbe manque** : complétés par les index EDF.
  - **Raccord sans saut** au premier relevé du ZLinky, dont les données ne sont jamais remplacées. Un nouvel import remplace le précédent.
  - **Après l'import**, tout est recalculé (jours, coûts, courbe 30 min, puissance max EDF), et les statistiques Énergie et les exports repartent de l'origine.
  - **Rapport** et contrôle avec `ma-conso-quotidienne` (arrondi au kWh). Sur une archive réelle de 3 ans : écart moyen de 0,33 kWh par jour, et total 2025 identique au total EDF.

## 0.4.0-beta11

- **Détail estimé de la facture** (page Par mois), comme sur la facture : énergie HT (fourniture et acheminement), accise sur l'électricité, abonnement HT (CTA comprise) et TVA, avec leur part et le total TTC. Les montants portent sur la période de facturation choisie, de son jour de début à hier. Les prix étant TTC, ces taxes sont déjà comprises dans le total.
- **Taux de taxes datés** (table `taux_taxes`, migration 005) : accise en c€/kWh HT, TVA sur la consommation et sur l'abonnement, réglables dans la page Par mois. Par défaut, les valeurs des grilles EDF au 15 septembre 2026 : accise 3,062 c€/kWh HT, TVA 20 %.

## 0.4.0-beta10

- **Export pour le comparateur d'offres de JC144** ([EDF_Simulateur_Prix](https://github.com/JC144/EDF_Simulateur_Prix)) : onglet Courbe 30 min, bouton « Télécharger le CSV », sur une période au choix. Le fichier `conso-courbe-30min_<PRM>_<début>-<fin>.csv` reprend exactement le format de son script d'export Enedis : heure locale de fin de demi-heure, puissance moyenne en W. Le simulateur le reconnaît à son nom, sans réglage.
  - **Jours complets seulement**, toujours en 48 lignes, car le simulateur déduit le pas du nombre de points du jour. Aux changements d'heure, les demi-heures qui n'existent pas valent 0 W, et celles qui existent deux fois sont réunies : l'énergie de la journée est conservée.

## 0.4.0-beta9

Correction du catalogue :
- **Catalogue** : les deux grilles Enercoop « FlexiWatt Nuit & Week-end » (26/02/2026 et 01/08/2026) passent du type `HC_HP` à `HC_NUIT_WEEKEND`, avec des prix de week-end égaux au prix HC. Avant, le week-end était compté en heures pleines, alors que cette offre le facture entièrement en heures creuses.
- **Vérification** : un avertissement signale un type incohérent avec le nom de l'offre : nom qui évoque le week-end sans type week-end, ou option Flex rangée en SEASONAL. Dans le mode IA, une telle offre est décochée par défaut.

## 0.4.0-beta8

- **Onglet Exports** : envoi vers **InfluxDB** (1.8 : base et utilisateur ; 2.x : organisation, bucket et jeton) et vers **VictoriaMetrics** (label `db`, Basic Auth facultative), au format « line protocol ».
  - **Données au choix** : jours (kWh par couleur et tarif, coûts, puissance max), heures (par couleur et tarif) et courbe 30 min. Mesures : `linky_tic_jour`, `linky_tic_heure`, `linky_tic_courbe`.
  - **Envoi automatique** à la fréquence choisie (15 min au minimum) : tout l'historique la première fois, puis les 3 derniers jours à chaque passage.
  - **Boutons** : tester la connexion, exporter maintenant, tout renvoyer, voir les métriques présentes.
  - **Secrets** : les mots de passe et jetons ne sont jamais renvoyés à l'interface.
- **Accès Grafana en lecture seule** à PostgreSQL : option `grafana_password` (utilisateur `grafana_ro`, base `linky_tic`, port 5432 à renseigner dans Réseau). La table interne `etat`, qui contient les secrets des exports, reste fermée.
- **Port 8100** : accès direct à l'interface sans passer par l'ingress, sans mot de passe. Il est désactivé par défaut (section Réseau).

## 0.4.0-beta7

- **Heures creuses et pleines d'après le compteur** : le tarif (HC ou HP) et la couleur de chaque demi-heure viennent de l'index qui a réellement monté, et non plus des horaires Tempo (22 h – 6 h). La courbe 30 min, son fond grisé et l'attribut `curves` du capteur suivent donc les plages programmées par Enedis dans le Linky, y compris les plages saisonnières de la réforme des heures creuses. Les horaires Tempo ne servent plus qu'en secours, pour une demi-heure sans consommation mesurée. Les kWh HC/HP par jour et les coûts venaient déjà des index : ils ne changent pas.

## 0.4.0-beta6

- **Type d'offre FLEX** (option Flex d'EDF) : la catégorie de chaque jour (Normal, Sobriété, Bonus) est fixée au jour le jour, comme Tempo, avec six prix (`flex_<normal|sobriete|bonus>_<hc|hp>`). La ranger en SEASONAL (saison basse et saison haute) ne refléterait pas son fonctionnement et ne laisserait pas de place aux jours Bonus. Le type est reconnu par la vérification et affiché dans l'onglet Offres. Le prompt du mode IA demande de l'utiliser et réserve SEASONAL aux vraies saisons du calendrier. Une offre FLEX se consulte, mais ne s'applique pas encore au calcul des coûts : il faudra d'abord des relevés de la TIC d'un compteur en option Flex.
- Catalogue livré avec l'add-on mis à jour : 211 grilles, avec la contribution n° 1 (EJP et trois offres Vert Électrique d'EDF).

## 0.4.0-beta5

- **Mon offre** (onglet Contrat) : toutes les offres actives du fournisseur sont listées, en deux groupes. Les « Offres Tempo » sont applicables ; les « Autres offres » se consultent seulement. Pour n'importe quelle offre, on peut choisir la puissance et voir ses prix et son historique. Avant, seules les offres Tempo apparaissaient : chez les fournisseurs sans Tempo, la liste ne contenait que « aucune offre Tempo » et la puissance restait vide.
- Le bouton « Appliquer cette offre » est grisé quand l'offre ne peut pas s'appliquer à un compteur Tempo, avec l'explication en dessous. La puissance du compteur reste présélectionnée quand on change de fournisseur.

## 0.4.0-beta4

- **Source de chaque grille** : la source d'une contribution (liens vers les grilles officielles, date du relevé) est portée par chacune des grilles ajoutées. Elle ne remplace plus la source de tout le fichier du fournisseur, qui gardait jusque-là la mention de ses autres grilles. L'onglet Offres l'affiche sous chaque offre, avec des liens cliquables.

## 0.4.0-beta3

Contributions au catalogue, après un premier essai réel (issue n° 1 du dépôt linky-tic-offres) :
- **Une case à cocher par offre** dans le rapport de vérification. « Appliquer chez moi » et « Proposer au catalogue commun » ne retiennent que les offres cochées ; leurs boutons indiquent le nombre retenu. Par défaut, les offres déjà connues et les offres suspectes sont décochées et marquées ⚠️ (prix isolé sur une puissance, champs ignorés, HC/HP inversés, abonnement décroissant). Plus besoin de modifier le JSON à la main pour écarter une offre.
- **Avertissements regroupés** : un même message pour plusieurs puissances d'une offre tient sur une ligne, par exemple « Zen Estival, 3, 6, 9 … 36 kVA (9 puissances) : champs ignorés … ». C'est aussi le cas dans le rapport du dépôt public, qui affiche désormais la colonne « Reprises de la grille existante ».

## 0.4.0-beta2

Contributions au catalogue : constat sur une vraie réponse d'IA (Manus, offres EDF).
- **Une contribution ne retire plus jamais une puissance.** Une grille qui en donne moins que la grille existante, par exemple seulement 3 et 6 kVA parce que les autres sont « en extinction » à la souscription, garde les puissances absentes avec leurs prix actuels. Avant, la fusion les supprimait, alors que les clients existants les paient encore. La vérification nomme ces puissances, et le tableau affiche une colonne « Reprises de la grille existante ».
- **Vérification renforcée** : elle signale un prix isolé sur une seule puissance quand les autres partagent la même valeur (erreur de recopie probable), et un abonnement qui baisse quand la puissance augmente.
- **« Déjà connue »** : une grille aux mêmes puissances et aux mêmes prix est reconnue comme telle, même si l'IA y a ajouté un « warning ».
- **Prompt du mode IA** : il précise de ne jamais retirer une puissance encore payée, et de ne pas inventer de champ pour une offre qui a plus de prix que son type n'en prévoit (heures « super creuses »).

## 0.4.0-beta1

Choix du fournisseur et de l'offre, et contributions au catalogue collectif.
- **Catalogue des offres** : 15 fournisseurs et 207 grilles, avec l'historique. Il est publié sur le dépôt public [linky-tic-offres](https://github.com/Marlboro62/linky-tic-offres). Il est livré avec l'add-on et téléchargé une fois par jour (option `url_catalogue`).
- **Onglet Contrat, « Mon offre »** : choix du fournisseur, de l'offre et de la puissance (celle du compteur par défaut). L'add-on applique les prix et l'abonnement de chaque période, historique compris, puis recalcule tous les coûts. Pour une offre renommée (Tarif Bleu → Tempo chez EDF), les grilles précédentes sont reprises. Le compteur étant en Tempo, seules les offres Tempo s'appliquent.
- **Abonnement daté** (table `abonnement`) : la page Par mois prend celui de l'offre, sinon celui saisi avec la mensualité.
- **Onglet Offres** : consultation du catalogue par fournisseur et par type, grilles terminées comprises.
- **Mode IA** : prompt au format du catalogue, avec les offres déjà connues. Le JSON collé est vérifié (types, champs, prix plausibles, HC plus cher que HP) et comparé au catalogue. On peut ensuite :
  - **Appliquer chez moi** : ajout immédiat au catalogue local, annulable ;
  - **Proposer au catalogue commun** : issue préremplie sur le dépôt public, validée par un modérateur.

## 0.3.0

Nouvelle page **Par mois** : le bilan de chaque mois de la période de facturation, comparé à la mensualité prélevée par le fournisseur.
- Mensualité et abonnement mensuel TTC saisis dans la page, avec le premier mois concerné (nouvel échéancier : nouvelle ligne). Ils sont enregistrés dans la base (table `mensualite`).
- Pour chaque mois : jours de données, kWh (HC/HP), jours Bleu/Blanc/Rouge, coût de la consommation, abonnement, total, mensualité, écart, solde cumulé.
- Statut : **Économie** (total au moins 5 % sous la mensualité), **Normal**, **Dépassement** (plus de 5 % au-dessus).
- Un mois incomplet, ou le mois en cours, est estimé au prorata des jours connus.
- Solde à ce jour et régularisation estimée en fin de période (mois à venir au coût moyen des mois connus).
- La période suit le « début de période » de la page Consommation (par exemple 13/10).

## 0.2.0

Nouvelle page **Consommation**, en kWh ou en euros (bascule en haut de page) :
- une carte par année, ou par période à partir d'une date choisie (par exemple le 13/10 pour une facture du 13 octobre au 12 octobre), avec l'évolution par rapport à la même période N-1, HC/HP, moyenne par jour ou prix moyen du kWh ;
- répartition HC/HP et par couleur Tempo de la période choisie (jours, HC, HP, total, part) ;
- comparaison mensuelle par année civile (barres) et évolution mensuelle par période (courbes) ;
- HC/HP par mois sur 12 mois glissants, ou les 12 mois précédents ;
- pics de puissance maximale par année, avec la puissance souscrite.

Graphiques : graduations arrondies.

## 0.1.2

- Couleurs Tempo : une valeur de STGE ou de LTARF republiée au retour du ZLinky (après « unavailable » ou « unknown ») ne fixe plus la couleur du jour. D'après la documentation du ZLinky, STGE, LTARF et SMAXSN-1 sont en lecture seule (non reportables) : Home Assistant peut alors republier une valeur de la veille.

## 0.1.1

- Puissance max : calculée d'après SMAXSN. Le ZLinky ne republie pas SMAXSN-1, qui peut rester figé plusieurs jours (4160 VA du 6 au 8 décembre, alors que le maximum du 6 était 5790 VA) ; il ne sert plus qu'en secours, pour un jour sans relevé SMAXSN, et seulement s'il a changé.
- Au démarrage, la puissance max calculée en 0.1.0 est effacée et tous les jours sont recalculés (import complet relancé, sans doublon).
- Tableau de bord : plus de « · » seul en fin de ligne quand l'évolution sur un an n'est pas connue.

## 0.1.0

Première version.

- Lecture des entités du LiXee ZLinky (ZHA) par l'API WebSocket de Home Assistant, en temps réel.
- Import de l'historique de Home Assistant au premier démarrage (statistiques des index, historique détaillé), puis rattrapage à chaque redémarrage.
- Base PostgreSQL intégrée dans `/data`, jamais purgée.
- Jours HC/HP par couleur Tempo, couleurs Tempo (STGE, LTARF, index), coûts avec grille de prix datée, puissance max avec son heure, courbe 30 min (CCASN).
- Capteur pour la carte content-card-linky-new.
- Statistiques externes pour le tableau de bord Énergie.
- Interface web en français par ingress.
