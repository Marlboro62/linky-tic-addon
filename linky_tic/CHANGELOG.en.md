# Changelog

🇫🇷 [Français](CHANGELOG.md) · 🇬🇧 **English** · 🇩🇪 [Deutsch](CHANGELOG.de.md) · 🇪🇸 [Español](CHANGELOG.es.md) · 🇷🇺 [Русский](CHANGELOG.ru.md) · 🇸🇦 [العربية](CHANGELOG.ar.md)

## 2.3.0-beta12

- **Zigbee2MQTT, two Linky TIC installations**: if both read the ZLinky from the same MQTT broker, they kept disconnecting each other and readings were lost. Each one now has its own connection name.

## 2.3.0-beta11

- **Linky in historical mode**: the day's maximum power is now smoothed over about 2 minutes, as the meter does. It is now close to the Enedis figure; before, a brief peak inflated it. Days already recorded do not change.

## 2.3.0-beta10

- **Current tariff**: written out in full at the top of the screen (« Toutes les heures », « Heures creuses »…) instead of the meter code, such as “TH..”.

## 2.3.0-beta9

- **Stuck instantaneous power**: if it stops changing while the kWh keep rising, the add-on reports it and advises reconfiguring the ZLinky.

## 2.3.0-beta8

- **Max power of the day**: it stayed empty when the meter left an old value stuck. It is now estimated in that case too.
- **EDF import**: it also fills the gaps in the half-hourly curve (ZLinky updated or restarted), without changing real readings or the day's total.

## 2.3.0-beta7

- **Linky in "historique" mode**: three-phase is now detected automatically, and the day's max power is estimated from the instantaneous power.
- **ZLinky v18**: with off-peak or Tempo contracts, the add-on no longer pushes this version and mentions the freeze reported to LiXee.

## 2.3.0-beta6

- **ZLinky version**: after a firmware update, the add-on could still show the old version. It now also reads the Home Assistant "Update" entity.
- **Yesterday's max power**: the value 0 of a newly installed ZLinky is no longer taken as a maximum.

## 2.3.0-beta5

- **Balance and adjustment**: when the billing period does not start on the 1st of the month, the cost of the last days is now deducted. Before, the balance was too favourable.
- **Subscribed power**: a value sent in amperes (60 A single-phase, 20 A three-phase) is converted to kVA.

## 2.3.0-beta4

- **"Yesterday" tile**: it now always shows the previous day, even if incomplete, and says so. Before, it showed the last complete day.
- **Total for a day**: an incomplete day (ZLinky installation, outage…) can be corrected in « Corriger la base » with the total from Enedis. The correction can be removed.

## 2.3.0-beta3

- **ZLinky firmware**: the installed version is shown at the top of the page. A window tells you when LiXee publishes a new stable version. The update is started in Zigbee2MQTT or ZHA: Linky TIC never modifies your ZLinky.

## 2.3.0-beta2

- **Moving home**: enter your move-in date in the **Consommation › Années** tab (“J'habite ici depuis le”). Nothing is counted, expected or estimated before that day. Until now, the first month was estimated as a full month.
- **Three-phase meter**: the instantaneous power read from Zigbee2MQTT is now that of all three phases, not just the first. Advice on the subscribed power is no longer given: the ZLinky only provides the maximum of each phase. Your kWh and costs were already correct.

## 2.3.0-beta1

- **MyElectricalData history**: recover its past years, as daily totals, in **Réglages › Données et sauvegardes**. Choose a backup of its add-on (`.tar`, not encrypted) or its database (`cache.db`, `myelectricaldata.db`), or paste a year. A single year can be removed. Your measured days never change.
- **Help and contact** (**Réglages**): report a problem, suggest an idea or ask a question.
- **No value from the ZLinky**: if the entity names or the topic are wrong, the interface says so (“À configurer”).
- **Large files**: through the Home Assistant menu, uploads over 16 MB are no longer refused.
- Includes all the fixes of stable version 2.2.3.

## 2.2.0-beta32

- **Tempo et réseau page**: the date is shown next to « Aujourd'hui » and « Demain », and before 6 am the header names the day that follows (« Jusqu'à 6 h … → Ven. 25 … »). A colour not yet published reads « annoncé vers 10 h 30 ».

## 2.2.0-beta31

- **Appareils page**: the drop-down list shows the appliances in alphabetical order.

## 2.2.0-beta30

- **Home page**: French public holidays and the day before them are announced under the greeting (« Veille de Noël », « Joyeux Noël ! »).
- **Header on a phone**: it stays on three lines when tomorrow's colour has not been announced yet (« à venir »).

## 2.2.0-beta29

- **Header on a phone**: three lines aligned to the screen width instead of four.
- **Appareils page on a phone**: names are no longer cut in the middle of a word in the previous periods.

## 2.2.0-beta28

- **Appliance chart**: dates are now shown beyond 40 days too.

## 2.2.0-beta27

- **Appareils page reorganised**: three tabs (contract, calendar year, free period), the appliance list next to the chart, and the full table in a foldable section.
- **Appliance chart**: by month over a long period, then the days of a month, then the hours of a day; in kWh or in euros.

## 2.2.0-beta26

- **Appareils page on a phone**: the tables fit the screen, with one Tempo colour per line.

## 2.2.0-beta25

- **Appareils page, Tempo contract**: the cost of each colour (blue, white, red) is shown under the off-peak and peak hours of every appliance, and a table gives the kWh and cost of the six rates for the selected appliance.

## 2.2.0-beta24

- **Appareils page, SQL backup**: besides downloading it, you can now send it to your destinations (NAS, WebDAV, disk…). It is now named `linky_tic_appareils_…`, and these copies are counted separately: they do not replace your automatic backups.

## 2.2.0-beta23

- **Appareils page, free period**: a **Remettre à zéro** (reset) button makes it start again from now, without touching “Mon contrat” or “Année civile”. Nothing is deleted: you can still pick dates, or undo.

## 2.2.0-beta22

- **Appareils page**: a drop-down list above the charts lets you switch from one appliance to another without going back up to the table.

## 2.2.0-beta21

- **Simpler Appareils page**: it now prices your own contract only. For each appliance: kWh and cost in off-peak hours, in peak hours, then the total. The comparison with other offers remains under **Budget**.

## 2.2.0-beta20

- **Two counters per appliance**: the **Consommation › Appareils** page shows your contract counter and, below it, a calendar-year counter. The latter runs from 1 January to 31 December and resets itself every 1 January, with nothing to set up; the totals of the finished year are kept.

## 2.2.0-beta19

- **Counter per appliance**: the **Consommation › Appareils** page can add up the kWh and cost of each appliance from a date of your choice. The counter is reset with one click, on a planned date (1 January, for example) or every year on your contract anniversary. Nothing is erased in Home Assistant, and the free date range is still available.
- **Previous periods**: at each reset, the totals of all appliances are kept in the add-on database. A manual reset can be undone. The **Sauvegarde SQL** button downloads the whole database, with these totals and the current period.
- **Off-peak and peak hours per contract**: for Tempo and HC/HP, each appliance shows its kWh and cost in off-peak (HC) and peak (HP) hours. The single-rate Base offer keeps one amount.

## 2.2.0-beta18

- **Production total too high**: if the panels' meter briefly goes through zero (a sum of unavailable sensors, for example), Home Assistant may count its whole total as production. The add-on now discards these hours, which are impossible for a home, and reports them in the log.

## 2.2.0-beta17

- **Production menu**: solar production leaves the Logement (Home) menu and gets its own menu with four pages: **Résumé** (summary, including the split between what you keep, export and buy), **Années** (years), **Mois** (months, in kWh or savings) and **Jours** (days). It only appears if production is recorded.
- **Clickable legend**: in the production chart, click “Production” or “Export” to hide that series and see the other one at its own scale.
- **Production total**: if the panels' meter drops and then returns to its value within three hours, the rise is no longer counted as production.

## 2.2.0-beta16

- **New features missing after an update**: some browsers or proxies kept the old interface script with the new page. Solar production or the version bubble could then be missing, without any message. Each version now loads its own files.

## 2.2.0-beta15

- **Meter number hidden in the logs**: the PRM is replaced by a dummy number, randomly created on your installation, starting with `00000`. You can share your logs without crossing it out. In **Réglages › Compteur**, the **Afficher le vrai** button shows your real number when needed. Sensors and exports keep the real number, and so do log lines written before this version.

## 2.2.0-beta14

- **Coloured version**, as in stable version 2.1.4: the version is shown in a bubble at the top, after « En ligne », **green** when the add-on is up to date, **orange** when it is one version behind, **red** from two. The beta counts newer betas and stable versions.
- **Solar production missing after a start**: when the Production page was opened before the connection to Home Assistant, it only showed the exported energy for several minutes. It now updates by itself.
- **Clearer Production page**: when your panels do not appear, the page says why (connecting, reading failed or no panel declared).

## 2.2.0-beta13

- **Solar self-consumption**, as in stable version 2.1.1: the **Production** page shows what your panels produce, what goes to the grid and what you use on site, with the self-consumption rate, the share of your needs and the savings in euros.
- **Appareils page with solar panels**: a device powered by the sun is no longer discarded because it exceeds what the Linky counted.
- **Visible version**: the version number is shown next to the « Linky TIC » name, including on the login page. The beta also carries a **BÊTA** label, so the two can no longer be confused when installed side by side.

## 2.2.0-beta12

- **Optional Devices page**: it is now hidden by default. To show it, turn on **Devices page** in the add-on configuration, then restart the add-on.

## 2.2.0-beta11

- **Appareils page: no more “no consumption” for a device that works.** If its meter stays at 0, its kWh and cost are estimated from the measured power and marked **≈**. As soon as the meter moves, its real value is used again.
- **Devices that used nothing**: the page shows their state, connected or not, on or off, and their current power.

## 2.2.0-beta10

- **“ZLinky silent” alert: no more false alarms.** It is only sent after 15 minutes without any value from the meter: restarting Home Assistant or Mosquitto no longer triggers it. The time shown is now Paris time (it was one or two hours behind).

## 2.2.0-beta9

- **Appareils page: real consumption is no longer left out when the Linky reading is late.** The device is now also compared with the consumption of the house during the hour before and the hour after.

## 2.2.0-beta8

- **New page Consommation › Appareils**: the consumption and cost of each device tracked by Home Assistant (water heater, plugs, breakers…), day by day and hour by hour, on Tempo, off-peak/peak (HC/HP) and flat-rate (Base) plans. CSV export.
- **Nothing to set up**: the page uses the “Individual devices” of the Home Assistant Energy dashboard, with their history.
- **False jumps left out**: after a power cut, a plug may send its whole total within one hour. An hour in which a device exceeds the whole house is not counted, and the page says so.

## 2.2.0-beta7

- **Exports: always with the meter number.** If the add-on started while Home Assistant was stopped, VictoriaMetrics could receive the whole history without a number, then a second time with it. The last number read is now remembered.
- **Effacer et tout renvoyer** (VictoriaMetrics) also removes the points stored without a meter number by older versions. If you already used it with beta 6, do it once more.

## 2.2.0-beta6

- **VictoriaMetrics: correct sums.** It kept a copy of the last 3 days at every export, which inflated the sums. Each point is now sent only once, when it is complete; a day's total arrives the next day, around 1 am.
- **To do once if you use VictoriaMetrics**: Réglages › Exports › **Effacer et tout renvoyer**, to remove the copies already stored. This deletion is permanent: points older than the add-on's history will be lost.
- **Tempo colour after a Home Assistant restart**: an old message from the meter, replaced right away, could give the day a wrong colour for a few minutes. It is now ignored.

## 2.2.0-beta5

- **Publishing right at startup**: sensors, statistics and the MQTT export go out as soon as the catch-up ends, instead of 5 minutes later. The MQTT export is no longer sent under “inconnu” before the meter has been read.
- **Two Linky TIC add-ons at once**: if another add-on publishes the same meter over MQTT, for example the stable version and the beta, a warning tells you.
- **Export that sends nothing**: an export that is enabled but badly configured, or failing, shows a yellow dot on Réglages, with the reason.

## 2.2.0-beta4

- **Two menus to choose from**: at the top with tabs, or on the left with every page visible. The button is to the left of the theme button, and each browser keeps its own choice.
- **Reorganised pages**: Accueil, Consommation, Budget, Tempo et réseau, Logement and Réglages. The former État tab is now split within Réglages: Compteur, Alertes, Données et sauvegardes, Accès.
- **Shorter pages**: long tables and rarely used settings are folded, and the comparison first shows the 15 cheapest offers plus yours.
- **Phone**: the Bilan mensuel and Mon offre pages no longer overflow.

## 2.2.0-beta3

- **Energy label: measured hot water**. If you know the actual consumption of your water heater, enter it in kWh per year: it replaces the per-occupant estimate. The field is optional.

## 2.2.0-beta2

- **Energy label: paraffin (kerosene) heater**, as main or backup heating, with the amount in litres per year. The page reminds you that a real DPE ignores a portable heater and uses the installed heating.

## 2.2.0-beta1

- **Estimated energy label** (**Mes données › Étiquette énergie**): an A to G rating from your last 12 months of consumption, floor area, heating (electric, heat pump, wood, gas, oil…) and hot water. It uses the official French DPE scale, but **it is not a DPE**.
- **Where your electricity goes**: estimated share of heating, hot water and the rest, compared with previous years.

## 2.2.4

- **Moving home**: enter your move-in date in the **Consommation** tab (“J'habite ici depuis le”). Nothing is counted, expected or estimated before that day. Until now, the first month was estimated as a full month.
- **Three-phase meter**: the instantaneous power read from Zigbee2MQTT is now that of all three phases, not just the first. Advice on the subscribed power is no longer given: the ZLinky only provides the maximum of each phase. Your kWh and costs were already correct.

## 2.2.3

- **MyElectricalData, remove a single year**: in the import card, choose the year to remove, or all of them. Useful when the first year has only a few days. Your measured days do not change.

## 2.2.2

- **MyElectricalData, from a backup**: choose the Home Assistant backup of the MyElectricalData add-on directly (`.tar`, not encrypted). Linky TIC finds the database in it, version 1 or 2. Version 2 needed this: its file is in a private folder that no share exposes.

## 2.2.1

- **MyElectricalData, every year at once**: choose its database file, `cache.db` (version 1) or `myelectricaldata.db` (version 2), in **Système › État › Importer l'historique MyElectricalData**. The file is read and then deleted, and only the daily totals are used.
- **Pasting a year** still works. The small arrow in MyElectricalData copies nothing when its page is opened over `http://`: use the file instead.
- **Large files**: from the Home Assistant menu, uploads over 16 MB were refused (restore, imports). This is fixed.

## 2.2.0

- **MyElectricalData history**: recover the years kept by MyElectricalData. Copy a year there with the small arrow on its card, then paste it in **Système › État › Importer l'historique MyElectricalData**.
- **Your measurements never change**: only days without any measurement are filled, and you can remove everything in one click. With the Base option, the cost is computed with your prices. With HC/HP (off-peak/peak) and Tempo, only the daily total is known.
- **Differences shown**: after the import, the page compares the days already measured with MyElectricalData and shows the missing or extra kWh.

## 2.1.7

- **Production total too high**: if the panels' meter briefly goes through zero (a sum of unavailable sensors, for example), Home Assistant may count its whole total as production. The add-on now discards these hours, which are impossible for a home, and reports them in the log.
- **Production total**: if the panels' meter drops and then returns to its value within three hours, the rise is no longer counted as production.
- **Clickable legend**: in the production chart, click “Production” or “Export” to hide that series and see the other one at its own scale.

## 2.1.6

- **New features missing after an update**: some browsers or proxies kept the old interface script with the new page. Solar production or the version bubble could then be missing, without any message. Each version now loads its own files.

## 2.1.5

- **Meter number hidden in the logs**: the PRM is replaced by a dummy number, randomly created on your installation, starting with `00000`. You can share your logs without crossing it out. In **Système › État**, the **Afficher le vrai** button shows your real number when needed. Sensors and exports keep the real number, and so do log lines written before this version.

## 2.1.4

- **Solar production missing after a start**: when the Production page was opened before the connection to Home Assistant, it only showed the exported energy for several minutes. It now updates by itself.
- **Clearer Production page**: when your panels do not appear, the page says why (connecting, reading failed or no panel declared).

## 2.1.3

- **Coloured version**: the version is shown in a bubble at the top, after « En ligne », **green** when the add-on is up to date, **orange** when it is one version behind, **red** from two. Details are in **Système › État**. The list of versions is read from GitHub every 6 hours; without Internet, the bubble stays grey.

## 2.1.2

- **Visible version**: the version number is shown next to the « Linky TIC » name, including on the login page. The beta also carries a **BÊTA** label, so the two can no longer be confused when installed side by side.

## 2.1.1

- **Solar self-consumption**: the Production page now shows what your panels produce, what goes to the grid and what you use on site, with the self-consumption rate, the share of your needs covered and the savings in euros. A chart shows each day's production above zero and export below.
- **Setting**: the panels in Home Assistant's Energy dashboard are used automatically; otherwise enter their energy meter (kWh) in the new `entite_production` option. Export remains the `entite_eait` option.
- **Without a sale contract**, the page no longer asks for a buy-back tariff, and small values on the chart are shown with their decimals.

## 2.1.0

- **Optional password**: under **Système › État › Accès à l'interface**, protect access without Home Assistant (Docker, Proxmox, port 8100). Off by default; never asked from Home Assistant. If you use the YAML sensors, copy their text again after enabling it.
- **Upcoming Tempo red days**: number of red days still to be drawn by the end of the month and the possible days, based on the CRE rules for winter 2026-2027 (6 red days by the end of December, 13 to 19 by the end of January…).
- **Phone**: the État tab no longer overflows.

## 2.0.4

- **YAML sensors without your meter number**: the text to copy no longer contains the PRM and can be shared safely. If you already pasted the old text, it keeps working. If you replace it, the sensors are created again: delete the old ones.
- **Prefix explained**: with a single meter, there is nothing to change.

## 2.0.3

- **Current day live**: today's consumption and cost only advanced by whole hours, and nothing was shown before 1 a.m. They now follow each meter reading, on the dashboard, the Linky card and MQTT.

## 2.0.2

- **False alert after midnight**: the “Jour Tempo ROUGE demain” (or BLANC) alert was sent again around midnight for the wrong day. The Tempo day changes at 6 a.m., and the alert now takes this into account.
- **Header from midnight to 6 a.m.**: “Jusqu'à 6 h” (until 6 a.m.) and “Ensuite” (then) replace “Aujourd'hui” and “Demain”, which were misleading.

## 2.0.1

- **Enedis history import**: the original Excel file is accepted even when the logo and header shift the table. There is no need to clean it by hand any more.

## 2.0.0

**New look, red days announced earlier, sensors without MQTT.** Includes the 0.9.12 betas. Your settings, database and sensors do not change.

- **New look**, replacing the old one: five menus instead of thirteen tabs, readable on a phone; header with the Tempo colours, TIC status and load; dashboard with a power gauge, Tempo season and trends. The PRM is in the État tab.
- **Alert dots**: red on Réseau (EcoWatt, peak day, red day, Enedis outage), yellow on Système (TIC offline, failed backup).
- **Red day announced**: as soon as RTE signals a peak day (PP), often two days ahead, the header shows it and a notification is sent if you turned them on.
- **Next 14 Tempo days**: published colour, announced red day, or colours still possible under RTE's rules. 24 and 31 December no longer count as possible red days.
- **Sensors without MQTT** (Système › Exports): about sixty sensors written directly to Home Assistant, or a YAML configuration to paste. Nothing is added by default, and the MQTT mode is unchanged.
- **Fixed: Linky card stuck on an old day.** Without a red day, “yesterday” stayed on the day of the last restart. Missing days come back by themselves.
- **Today's colour**: read from RTE if the meter does not give it.

## 0.9.12-beta3

Beta: to try before the stable version.

- **Linky card stuck on an old day**: without a red day, “yesterday” stayed on the day of the last Home Assistant restart. A day now ends even if the red index does not move. Missing days come back by themselves.
- **Next red day announced**: no more error in the Home Assistant log when updating.

## 0.9.12-beta2

Beta: to try before the stable version. **Red days announced earlier, sensors without MQTT.**

- **Red day announced**: since November 2026, a PP day is a Tempo red day. As soon as RTE signals it, often two days ahead, a badge shows it in the header and a notification is sent. The official colour takes over once published.
- **Next 14 days** (Réseau tab, and 7 days on the dashboard): published colour, announced red day, or colours still possible under RTE's calendar and quotas.
- **Sensors without MQTT** (Exports tab): about sixty sensors written directly to Home Assistant, or a YAML configuration to paste. The MQTT mode is unchanged, and nothing is added by default.
- **New sensors**: “Jour PP après-demain” and “Prochain jour rouge annoncé”.
- **End of season**: 24 and 31 December no longer count as possible red days.

## 0.9.12-beta1

Beta: to try before 0.9.12. **New look.**

- **Grouped tabs**: five entries instead of thirteen (Tableau de bord, Mes données, Contrat, Réseau, Système), with drop-down menus. Everything fits on a phone.
- **Header**: today's and tomorrow's Tempo colours, TIC status, current rate and load against the subscribed power. A single theme button. The PRM is in the État tab.
- **Alert dots**: red on Réseau (EcoWatt, peak day, red day tomorrow, Enedis outage), yellow on Système (TIC offline, failed backup).
- **Dashboard**: greeting, power gauge, Tempo season, trends, hatched off-peak hours and an average line on the chart.
- **Beta branch**: betas are no longer offered to everyone. This version installs next to the stable one; `publier_capteur` and `publier_statistiques` are off by default.

## 0.9.11

**Database backed up to several NAS, Eco-Devices read live, current day in the card.** Includes betas 1 to 5.

- **Direct backup over CIFS/SMB and NFS** (État tab): enter the folder address, `\\192.168.1.22\Partage\linky_tic` or `192.168.1.22:/volume1/Partage/linky_tic`. Nothing to mount in Home Assistant or on the Proxmox host.
- **Several destinations**: up to 20 (Synology, OpenMediaVault, Windows, WebDAV, USB drive…), each with its own frequency and number of copies, served at the same time. If one is down, the others are still served and it is retried an hour later. An existing WebDAV setting is kept.
- **Precise messages**: wrong password, share not found, insufficient rights, disk full, copy left on the local disk…
- **Eco-Devices**: it can replace the ZLinky. The current rate, today's and tomorrow's colours, the tariff option and the subscribed power are read from its power entity (`entite_sinsts` option). See the documentation.
- **PRM entered by hand** (optional `prm` option), for sources that do not give it.
- **Current day without MQTT**: new sensor `sensor.tic_linky_<PRM>_today` (kWh since midnight, cost, off-peak/peak, colour), updated every 5 minutes and read by the `content-card-linky-new` card 0.19.0.
- **Menu still hidden for a non-administrator profile** after the update: turn “Show in sidebar” off and on again on the add-on page, or restart Home Assistant.

## 0.9.11-beta5

Beta: to be tried before 0.9.11.

- **Current day without MQTT**: new sensor `sensor.tic_linky_<PRM>_today`, with the consumption since midnight, its cost, the off-peak/peak split and the colour, updated every 5 minutes. The `content-card-linky-new` card 0.19.0 finds it by itself.

## 0.9.11-beta4

Beta: to be tried before 0.9.11.

- **PRM entered by hand** (optional `prm` option): for sources that do not give the delivery point number, such as an Eco-Devices. The Linky card sensor and the MQTT export then use this number. Outside Home Assistant OS, the field is in the Configuration tab.
- **Eco-Devices**: the current rate (peak or off-peak), today's and tomorrow's colours, the tariff option and the subscribed power are read from the power entity (“Téléinfo 1”, `entite_sinsts` option). The documentation explains how to read its sensors instead of the ZLinky.

## 0.9.11-beta3

Beta: to be tried before 0.9.11.

- **Direct CIFS/SMB and NFS connection**: enter the folder address, for example `\\192.168.1.22\Share\linky_tic` (as in Windows Explorer) with a user and password, or `192.168.1.22:/volume1/Share/linky_tic` for NFS. Nothing has to be mounted in Home Assistant or on the Proxmox host any more, and missing folders are created.
- **Precise messages**: server off, password refused, share not found, insufficient rights or disk full. An `http://` address entered for a share is refused with an explanation.

## 0.9.11-beta2

Beta: to be tried before 0.9.11.

- **Copy left on the local disk**: if the chosen folder is neither on a network share nor on another disk, the destination shows “⚠️ disque local” (local disk) and explains how to add the share, instead of “à jour” (up to date). The test, the grouped backup and the log also report it.

## 0.9.11-beta1

Beta: to be tried before 0.9.11. **Database backed up to several NAS, PCs and hosts at once.**

- **Several destinations** (Status tab, “Sauvegarder la base” card): up to 20, each with its own name, frequency and number of copies. The database is exported once, then sent to all of them at the same time; if one is down, the others are still served and it is retried an hour later. **Tout sauvegarder maintenant** (back up everything now) button. An existing WebDAV upload is kept.
- **Network share or disk**: new destination type, for a CIFS/SMB or NFS share (Synology, OpenMediaVault, Windows…) or a USB disk.
- **Mounted by Home Assistant**: add the share in *Settings › System › Storage*, with the “Share” usage. It appears in `/share/<name>`, and the interface suggests the shares already mounted. For this, the add-on gets write access to `/share`.
- **NAS offline**: nothing is copied to the Home Assistant disk instead of the share; the failure is logged and retried an hour later.
- **WebDAV**: a 405 error now tells you that the address or port is not a WebDAV server.

## 0.9.10

**Menu visible to every profile, read-only for non-administrators.**

- **Sidebar**: the “Linky TIC” entry only appeared for Home Assistant administrators. All users now see it. To hide it for a profile, edit that profile's sidebar.
- **Read-only**: a non-administrator can view consumption, costs, the load curve, the contract, the comparison and the grid. The Exports and Status tabs and all input forms are hidden, and the add-on also refuses their changes. A “Lecture seule” (read-only) badge shows it.
- **Unchanged**: full access for administrators, through the direct port 8100 (no password, disabled by default) and outside Home Assistant OS.

## 0.9.9

Interface fixes.

- **“—” instead of “-1.0”**: on a fresh installation, the “HC / HP yesterday” tile of the dashboard showed “-1.0 / -1.0 kWh” until a day had been recorded. It now shows “—”, like the other tiles without data.
- **Configuration on first opening** (outside Home Assistant OS, for example in a Proxmox container): as long as Linky TIC is not configured, the interface opens on the Configuration tab instead of the dashboard.

## 0.9.8

Same as 0.9.8-beta1, tried on a real installation (billing period from 13/10).

- **Billing period from the exact day** (By month tab): a period starting on 13/10 no longer counts 1–12 October, which belong to the previous bill. The first month only counts its days within the period, and the last days (1–12/10 of the following year) form a final row, without an instalment. The consumption and cost shown now match the bill breakdown.
- **Seasonal estimated adjustment**: each month to come is estimated at the cost of the same month the previous year, if fully known, instead of the average of the past months (which overestimated summer after a period starting in winter). Without history, the average daily cost of the known months is used. Each month's estimate is shown in the table, and the MQTT entity "Régularisation estimée" follows the same calculation.

## 0.9.8-beta1

Beta: to try before 0.9.8.

- **Billing period from the exact day** (By month tab): a period starting on 13/10 no longer counts 1–12 October, which belong to the previous bill. The first month only counts its days within the period, and the last days (1–12/10 of the following year) form a final row, without an instalment. The consumption and cost shown now match the bill breakdown.
- **Seasonal estimated adjustment**: each month to come is estimated at the cost of the same month the previous year, if fully known, instead of the average of the past months (which overestimated summer after a period starting in winter). Without history, the average daily cost of the known months is used. Each month's estimate is shown in the table, and the MQTT entity "Régularisation estimée" follows the same calculation.

## 0.9.7

- **By month**:
  - "Payments made" no longer counts months without a payment (€0);
  - "Actual cost" becomes "Cost of the period", which states that the current month is extrapolated to the whole month;
  - "Estimated adjustment" only appears when months are still to come in the period (otherwise it repeated the balance);
  - no more €0 instalment line in the chart;
  - "Normal" status in grey, so it is no longer confused with "Saving" (green);
  - a subscription not entered with the instalment shows "—" (the offer's subscription applies).
- Tab bar tightened on medium screens: it fits on one line at about 1,000 px wide.

## 0.9.6

- **Faster installation and updates**: Home Assistant downloads the ready-made image from ghcr.io (amd64 and aarch64) instead of building it on your machine. Dependency versions are pinned: the image is the one that was tested.
- **AppArmor profile**: the add-on can only write to its own data (`/data`) and temporary folders, and only runs the programs of its image. Better security rating in Home Assistant.
- Add-on monitoring now uses the image's `HEALTHCHECK` (same `/api/sante` check of the interface and the database) instead of the old `watchdog` option: the Supervisor still restarts the add-on if it stops responding.
- Add-on options translated into English in Home Assistant.

## 0.9.5

- **Fix**: the `grafana_password`, `admin_password` and `mode_demo` options were ignored, because `jq`, which reads them at startup, was missing from the image. PostgreSQL access for Grafana (`grafana_ro`), full access (`linky_admin`) and demo mode work again. The log shows "Accès Grafana activé" when the password is taken into account.
- The build now checks that `jq` is present in the image.

## 0.9.4

- Texts, documentation and bundled catalogue rewritten; offer catalogue updated (Enercoop "FlexiWatt Nuit & Week-end" grids as `HC_NUIT_WEEKEND`). No functional change.
- The content-card-linky-new card sensor is served by the interface route `api/capteur`.

## 0.9.3

- **Fix the database**: the **EAIT** injection register (production) can be fixed like the other registers (reported on the HACF forum); production is recalculated immediately. Useful to remove old readings in Wh, recorded before the automatic conversion of 0.9.2.
- Registers in the list are named according to the meter option: "EASF01 Base", "EASF01 HC" / "EASF02 HP", or the six Tempo registers.

## 0.9.2

- **Entity units converted automatically** (reported on the HACF forum): a ZLinky publishing its registers in **Wh** (or MWh), or its power in **kVA** / **kW**, no longer needs to be switched to kWh and VA. Each entity's unit is read (initial state and each new state) and the value converted; history read from Home Assistant uses the entity's current unit, and its statistics are requested directly in kWh. Before, registers in Wh were taken as kWh (values 1,000 times too large) and a unit change created a huge jump on a single day.

## 0.9.1

- **Tempo colour of days**: the meter clock runs a few seconds ahead of Home Assistant's; the STGE value of the new Tempo day, dated 5:59 am, was filed under the previous day and replaced its colour (a Sunday shown as "Red", for example). Fixed:
  - a value read between 5:50 and 6:10 am no longer sets the colour;
  - each day takes the colour **most often read** from the meter (today's colour, otherwise announced the day before, otherwise LTARF): an old value republished by Home Assistant (at night, when the ZLinky comes back) no longer wins. This vote is redone at each cycle over the last days.
  - On first startup, the colours read from the meter are **recalculated once over the whole history**, then the days recalculated. Manual corrections keep priority. Costs were not affected (they come from the registers).

## 0.9.0

- **Enedis history import** (requested on the HACF forum): for non-EDF customers, daily data downloaded from the Enedis website (`.xlsx` read directly, or a sheet saved as CSV) is imported from **État › Importer l'historique Enedis**.
  - Values in kWh or Wh, consumption or cumulative registers, Excel dates: everything is recognised; a file announced as "index" but containing daily consumption is read as such.
  - Consumption is imported for the base option; injected production, for every option. The register is rebuilt backwards from the first ZLinky reading (or EDF import), which is never replaced.
- **Solar production and EDF OA buy-back** (requested on the HACF forum): new **☀️ Production** tab, shown as soon as the meter publishes the injection register (EAIT).
  - Production per day, month and contract year, chart of the last 30 days.
  - **Buy-back contract**: commissioning date and dated tariffs (revised each year); each day's income at the tariff in force.
  - MQTT export and discovery: production today, yesterday, this month and over the contract year, income for the month and year, **buy-back tariff** (return price for the Energy dashboard).
  - Calculation from the register's hourly maximums, done by PostgreSQL: fast even with thousands of readings a day.
- Local demo: `LINKY_TIC_DEMO_SOLAIRE=1` adds fictitious solar panels and a buy-back contract.

## 0.8.2

- **Dashboard**: two tiles for the current day, **Aujourd'hui** (kWh since midnight, cost, calculation time) and **HC / HP aujourd'hui** (today's colour and current rate; hidden with the base option).
- **Live**: when the dashboard opens, the current day is recalculated (at most once a minute, on top of the 5-minute cycle), and the tiles and chart refresh every minute while it is displayed.
- More compact tiles: all nine fit on one line on a wide screen, and the value no longer wraps.

## 0.8.1

- **Max power**: the bar of a peak recorded before 6 am takes the Tempo colour of the previous day (the Tempo day runs from 6 am to 6 am), no longer that of the day starting at 6 am (reported on the HACF forum). The tooltip shows the day's colour at the time of the peak.

## 0.8.0

- **Base and off-peak (HC/HP) options**: Linky TIC is no longer limited to meters on the Tempo option (requested on the HACF forum).
  - The option is **read from the meter** (NGTF: `BASE`, `H PLEINE/CREUSE`, `TEMPO`), or forced by the new `option_tarifaire` option (also in the Configuration tab outside Home Assistant OS). An option change restarts the history calculation.
  - Registers read according to the option: EASF01 for base; EASF01 (HC) and EASF02 (HP) for off-peak; all six for Tempo.
  - Outside Tempo, no day colour: screens show **Base**, or **HC** and **HP**, with no Blue / White / Red columns or legends; the colour dots in the header are hidden.
  - **Contract**: **Base** or **HC/HP** offers from the catalogue apply according to the option (grid history included); manual entry asks for one price (base) or two (HC and HP).
  - **Comparison**: the hand-entered grid is priced in the meter's option.
  - **Energy statistics**: `linky_tic:conso_base` / `cout_base`, or `conso_hc`, `conso_hp`… outside Tempo.
  - **MQTT export and discovery**: entities **Index Base**, **Index HC** / **Index HP**, **Prix Base** or **Prix HC** / **Prix HP**; White and Red prices and yesterday's colour are no longer published outside Tempo.
  - EDF file import outside Tempo: the curve is imported (off-peak hours from 10 pm to 6 am).
- Local demo: `LINKY_TIC_DEMO_OPTION=BASE` or `HC` for a fictitious meter on another option.
- Interface: a tab opened by a direct link waits for the Linky TIC state (meter option) before showing.

## 0.7.1

- **Tempo prices in the MQTT export** (requested on the HACF forum): new `prix` topic with the current grid, `BLEU`, `BLANC` and `ROUGE` × `HC` and `HP` in €/kWh incl. VAT, and the monthly subscription. These values follow the offer chosen in **Contrat**, kept up to date by the offer catalogue (or your entered prices).
  - Home Assistant discovery: 6 entities **Prix bleu HC** … **Prix rouge HP** (EUR/kWh) and **Abonnement mensuel**; the first carries the whole grid as attributes.
  - MQTT message viewer: "Prix" category.

## 0.7.0

- **Configuration tab outside Home Assistant OS** ([linky-tic-proxmox](https://github.com/Marlboro62/linky-tic-proxmox) LXC container…): the ZLinky source (Zigbee2MQTT: broker, port, topic, credentials, TLS; or Home Assistant entities) and Home Assistant (address and long-lived token, optional with Zigbee2MQTT) are set in the interface.
  - On first opening, the tab opens automatically: as long as nothing is set, Linky TIC waits without connecting.
  - **Tester le broker** (waits for a ZLinky message on the topic) and **Tester Home Assistant** buttons.
  - **Enregistrer et redémarrer** writes the settings to the options file and restarts Linky TIC (systemd); secrets are never sent back to the interface.
- Outside Home Assistant OS, the "Broker de Home Assistant" box of the MQTT export is disabled (no Supervisor).
- In the add-on, nothing changes: settings stay in the Home Assistant Configuration tab, and the interface tab does not appear.

## 0.6.0

- **Zigbee2MQTT source** (`source: mqtt` option): the ZLinky is read **directly from the Zigbee2MQTT topic** (`zigbee2mqtt/Lixee` by default, broker and credentials in options), without going through Home Assistant. Useful when Zigbee2MQTT runs on another server, and for installation in an LXC container ([linky-tic-proxmox](https://github.com/Marlboro62/linky-tic-proxmox)).
  - LiXee converter keys used: registers `current_tier1…6_summ_delivered` (EASF01 to 06), `current_summ_delivered` (EAST), `current_price` (LTARF), `current_tarif` (NGTF), `status_register` (STGE), `apparent_power` (SINSTS), `active_power` (CCASN), `active_power_max` and `drawn_v_a_max_n1` (SMAXSN), `available_power` (PREF), `site_id` (PRM).
  - Only changing values are recorded (Zigbee2MQTT republishes the whole message).
  - Home Assistant becomes **optional**: without a token, entities arrive through the MQTT export with discovery; with Home Assistant, the sensor, Energy statistics and notifications remain available.
  - Status tab: source used and broker status. Automatic reconnection to the broker.
- The default source stays `ha`: nothing changes for an existing installation.

## 0.5.1

- **Demo mode**: the TIC is no longer shown "offline" after 15 minutes. The fictitious ZLinky sends nothing continuously; it is now always considered online (Status tab, "TIC en ligne" MQTT entity, "ZLinky muet" alert).
- **Online demo** on GitHub Pages: https://marlboro62.github.io/linky-tic-addon/demo/ (frozen snapshot, actions disabled).

## 0.5.0

First stable and public version. It includes all the work of betas 0.4.0-beta1 to beta33 (details below):
- daily consumption, off-peak/peak per Tempo colour, costs with dated grids, max power and 30-min curve, **from the ZLinky's TIC alone**, with the history before the ZLinky (EDF archive);
- instalments, balance and estimated adjustment, bill breakdown, **comparison of every offer** in the shared catalogue;
- **Grid tab**: Tempo and end of season, EJP, PP days, EcoWatt, carbon intensity, Enedis services, with no account;
- Home Assistant **notifications**, **subscribed power analysis**, **MQTT export** with Home Assistant discovery (about sixty entities, including the current kWh price), InfluxDB and VictoriaMetrics, **Grafana** dashboard;
- **hot** Home Assistant backup, watchdog, database export and restore, WebDAV upload, **demo mode**.

Other changes in this version:
- **Demo mode**: the Tempo card of the Grid tab is calculated from the fictitious calendar.
- **Fixed**: opening or reloading the page directly on the Comparison tab showed "Cannot access 'CP' before initialization"; the initial tab is now opened once the whole script has loaded.
- **Fixed**: when opening on a tab (`#etat` link…), the browser scrolled the page to the section of the same name. Tab links are now of the form `#/etat`; old ones are still recognised.
- Public repository: installation without a token, "Add repository" button, demo screenshots in the README, MIT license.

## 0.4.0-beta33

- **End of Tempo season** (Grid tab, Tempo card): red days left against the working days they can still fall on (Monday to Friday, excluding public holidays, until 31 March), i.e. the share of upcoming working days that will be red and the average number per week; same calculation for white days (excluding Sundays, until 31 August). MQTT entity "Jours ouvrés à venir en rouge" (%).
- **Database size** (Status tab): total size, largest tables and readings added over 30 days. Raw readings are not reduced: they are used to recalculate the whole history when a price grid changes, and they only take a few tens of MB.

## 0.4.0-beta32

- **Current kWh price** (MQTT, €/kWh incl. VAT): price of the current colour and hour from your grid. To choose in the Energy dashboard as "entity with current price", to also price the consumption of each tracked device.
- **MQTT discovery resent only when it changes** (or when the broker changes), and at least once an hour; always resent with "Publier maintenant". Less traffic, especially through a Mosquitto bridge.
- **Shared calculation**: the MQTT export and notifications use the same content, calculated once per 5-minute cycle.
- **Instalment alert**: only from 7 days of data in the month (at the start of a month, a single red day inflated the estimate).

## 0.4.0-beta31

- **Grid tab reorganised**: "Today / Tomorrow" summary banner at the top (Tempo, EJP, PP day, EcoWatt, carbon); ordered grid: Tempo, EJP and EcoWatt, then PP days in double width (rules on the right) next to carbon intensity, then Enedis service status across the full width. No more large gaps between cards; 2 columns then 1 on narrower screens.
- **EcoWatt**: days in chronological order, starting from today.

## 0.4.0-beta30

- **EJP days** (MQTT): "Oui" / "Non" instead of "Activé" / "Désactivé" (sensors instead of binary sensors; the old ones are removed from Home Assistant automatically). Unknown value until the EDF calendar is read.
- **Instalment status** (MQTT): "Économie", "Normal" or "Dépassement" instead of the raw value.

## 0.4.0-beta29

- **Home Assistant notifications** (Status tab): red (or white) Tempo day tomorrow, PP or EJP day tomorrow, orange or red EcoWatt, instalment exceeded, power close to the limit (daily maximum, adjustable threshold), silent ZLinky. Each alert is sent only once; service of your choice: persistent notification or `notify.*` (mobile app). "Envoyer un test" button.
- **Subscribed power** (Power tab): one-year maximum, 95th percentile, days above 90 % and 100 %, advice (keep, lower, raise one step) and yearly subscription difference from your offer's catalogue.
- **MQTT**: load rate, instalment balance and estimated adjustment (following the period start of the Consumption tab, now also kept by the add-on), advice and days close to the subscribed power, one-year max power. With Tempo, registers named "Index HC Bleu"… and enabled; injection register (EAIT) published if present.
- **Comparison**: the distributor's off-peak hours **read from the meter** (distributor register of STGE, last 30 days), used by default and offered next to manual entry.
- **Grafana**: ready-to-import dashboard (`grafana/linky-tic.json`), queries checked against the real schema in the tests.
- **Status tab**: load rate, injection register (EAIT) if present, and STGE "pointe mobile" bits explained: with Tempo, the meter reports today's colour there (PM0 blue, PM1 white, PM2 red) and, as advance notice, tomorrow's.

## 0.4.0-beta28

- **Hot Home Assistant backup**: the add-on no longer stops during backups. Just before, the database is copied by `pg_dump` into `/data/sauvegarde_ha` (consistent copy), and the PostgreSQL files are excluded from the backup. After a restore, the database is rebuilt from that copy at startup. A copy left behind on a running system is simply deleted, without touching the database.
- **Watchdog**: `/api/sante` route (interface and database); the Supervisor restarts the add-on if it stops answering.
- **TIC online**: the add-on tracks the last value received from the ZLinky. Offline if nothing for 15 minutes or if the ZLinky is unavailable in Home Assistant: Status tab, and MQTT entities "TIC en ligne" and "Dernière valeur du ZLinky" (diagnostic).
- **CI**: interface syntax (JavaScript) and shell scripts checked, and a full test of the hot backup in the image (copy, restore, forgotten copy).

## 0.4.0-beta27

- **EcoWatt without an account: forecast from D to D+3** read as RTE's monecowatt.fr site does (public signal file), instead of only ODRÉ's past days, which stop the day before.
  - Same reading as the site: day level and hour-by-hour slots; an old file is shifted, and days with no published signal are "no alert" (shown as "par défaut" in the Grid tab).
  - Past days remain ODRÉ's; without monecowatt.fr, back to ODRÉ alone. The RTE API key keeps priority if entered.
  - "EcoWatt aujourd'hui" and "EcoWatt demain" entities: low-carbon production, no alert, tight or very tight power system.

## 0.4.0-beta26

- **Home Assistant MQTT discovery** (MQTT card, ticked by default): Home Assistant creates the "Linky TIC" device and about fifty entities from the export messages: power, Tempo colours, registers, consumption and cost (day, previous day, week, month, year), estimated bill of the month and difference with the instalment, Tempo, EJP and PP days left, EcoWatt, carbon intensity, Enedis APIs, offer rank and possible saving, version and last publication.
  - Configurations under `homeassistant/<component>/linky_tic_<PRM>/<entity>/config` (adjustable prefix), always retained; unticking the box clears them.
  - Availability tracked by the `etat` topic. Registers EASF01 to EASF06 are disabled by default.
  - New fields in messages: `aujourdhui` and `demain` for PP days and EcoWatt, `economie` in the comparison.
  - With an external broker, the card shows the lines to add to the `bridge.conf` of a Mosquitto bridge.

## 0.4.0-beta25

- **Energy statistics**: for cost statistics (€), the `unit_class` metadata is now sent explicitly, with the value `null`. It was omitted, which caused the Home Assistant warning "recorder/import_statistics called without specifying unit_class in metadata" at every import (more than 1,200 times); these imports would have been rejected from HA 2026.11.

## 0.4.0-beta24

- **MQTT export** (Exports tab): all data is published as JSON, as retained messages, under `linky_tic/<PRM>/`.
  - **Content**: status, instantaneous values, consumption (today, yesterday, week, month, year, last 7 days), monthly summary, grid signals (Tempo, EJP, PP days, EcoWatt, carbon, Enedis) and offer comparison.
  - **Broker**: Home Assistant's (Mosquitto) by default, with credentials provided by the Supervisor (`services: mqtt:want`), or any broker (host, port, credentials, TLS).
  - **Settings**: prefix, QoS, retain and frequency.
  - **Buttons** Test connection and Publish now. The **Messages MQTT** card reads the broker back and shows messages by category.
  - The last message is sent with QoS 1 and acknowledgement: no QoS 0 message is lost on disconnection.
- Form checkboxes aligned with their text (MQTT, WebDAV).
- The PC demo works on Windows with the MQTT export ("selector" loop); `pg_dump` and `psql` commands run in a separate thread.

## 0.4.0-beta23

- **PP days (peak periods)** in the Grid tab: PP signals of the capacity mechanism, read from RTE's public API (services-rte.fr, no account).
  - **Today, tomorrow and the day after**: PP day, non-PP, awaiting publication, or out of period.
  - **"Next announcement" banner**: a PP day is announced at D-2 noon or D-1 9:30 am, a non-PP day the day before at 7 pm.
  - **Counters**: days signalled out of 22 and left, 6 of them before 31 December.
  - **Season dates** (1 November → 31 March) and date of the last RTE publication.
  - **Rules in plain language**: working days only; never weekends, public holidays, 24 and 31 December; announced from D-3 if EcoWatt is orange or red; a PP day is never cancelled.

## 0.4.0-beta22

- **Grid tab**: five cards, read directly from public sources, with no account or Home Assistant integration.
  - **Tempo** (RTE): today, tomorrow, days used and left in the season.
  - **EJP** (EDF): today, tomorrow, days called and left, last EJP days.
  - **EcoWatt** (RTE): hour-by-hour signal. Past days come from open data; the forecast for the next 4 days requires an optional RTE key (`rte_ecowatt_cle` option).
  - **Carbon intensity** (RTE éCO2mix): gCO₂eq/kWh, fossil share, 24-h low and high, hourly curve, household CO₂ for the day.
  - **Enedis service status** (DataHub): the production Data Connect APIs.
- **Comparison**: EJP offers are priced on the **real EJP days** from the EDF calendar, and are no longer marked ≈.
- `signaux` and `rte_ecowatt_cle` options.

## 0.4.0-beta21

- **Wider interface**: the page uses up to 1,920 px width (instead of 1,280 px), like the navigation bar. The comparison table fits entirely on a wide screen, and long offer names wrap.
- **Comparison**: in the "La moins chère" tile, the difference is on its own line ("… over the period, i.e. … per month"). The double "· ·" is gone.

## 0.4.0-beta20

- **Consumption per year and per contract period, together**: the calendar-year cards (1 January → 31 December) stay displayed, and a second series of cards follows the **contract date** ("Début du contrat", e.g. 13/10). Each period restarts on that date, like bills and the payment schedule. Both series are compared with the same period of the previous year, in kWh or €. The page analyses (split, monthly comparisons) and the Monthly page follow the contract period.

## 0.4.0-beta19

- **Offer comparison** (new tab): your real consumption over the period (last 12 months by default), half-hour by half-hour, priced at the current rate of each catalogue offer for your power, subscription included.
  - **Ranking** from cheapest to most expensive. **Your offer** (catalogue or entered grid) is highlighted at its rank.
  - **Difference** with your offer over the period and **per instalment**. The dashboard also gives the estimated instalment with the cheapest offer.
  - **Every offer type** is priced: Base, HC/HP, Tempo, EJP, Base Week-end, HC Week-end, HC Nuit & Week-end, Seasonal, Flex.
  - **Filter by offer type**.
  - Adjustable **off-peak hours** for HC/HP offers (time slots of your delivery point).
  - **Approximations** marked ≈: EJP, Flex and peak days taken equal to Tempo red days.

## 0.4.0-beta18

- **Demo mode**: one year of fictitious, credible data (Tempo calendar for each season, 9 kVA electrically heated home, EDF Tempo offer, instalments), run through the same engine as the EDF import.
  - In the add-on: `mode_demo` option, with a separate `linky_tic_demo` database. Nothing is read from or written to Home Assistant, and a "Mode démo" banner is shown.
  - On a PC: `python -m linky_tic.demo`, with a portable PostgreSQL in a temporary folder, at http://localhost:8099.
- **Fix the database** (Status tab):
  - force the Tempo colour of a day, with priority over the meter and reversible;
  - show then delete the readings of a period;
  - recalculate a period.
  Each fix is logged and followed by a recalculation.
- **Full access** to the database: `admin_password` option (user `linky_admin`, read-write, port 5432) for pgAdmin or DBeaver.
- **Back up the database** (Status tab):
  - download of a `linky_tic_….sql.gz` export (`pg_dump`);
  - restore from that file, all or nothing, after a copy of the current database;
  - automatic upload over **WebDAV** (Synology, Nextcloud, ownCloud…), with adjustable frequency and copy rotation.

## 0.4.0-beta17

- **Complete README**: presentation and advantages, requirements (Zigbee2MQTT or ZHA), installation, options, getting started, prices and bills, Tempo colours, EDF history, InfluxDB, VictoriaMetrics, Grafana and JC144 exports, backups, limitations, development.
- **Add-on documentation** (Documentation tab) updated: tomorrow's colour from RTE, theme, entry of excl.-VAT bill prices, bill breakdown, `url_catalogue`, `rte_tempo`, `grafana_password` and `debug` options.
- Add-on description rewritten.

## 0.4.0-beta16

- **Tomorrow's colour read directly from RTE**, with no dependency on another integration: the add-on queries RTE's public open data (`tempoLight`, the source of the "Calendrier Tempo" page on services-rte.com, no account or key), every 15 min from 10 am to midnight until the colour is published, otherwise every hour. "Tomorrow's colour published by RTE" option (enabled by default).
- The beta15 "Tomorrow's colour announced by RTE" option (an entity from another integration) is removed.
- **No more dependency on another integration**: the "Tempo price entity prefix" option, which prefilled the grid on first startup with external price entities, is removed. On first startup, the log invites you to choose your offer in Contrat → Mon offre.
- Between midnight and 6 am, "tomorrow" correctly means the Tempo day starting at 6 am.
- **New "glossy green" theme**, dark and light, replacing the old blue theme: glass cards with a green sheen, shiny green buttons, off-peak hours in green and peak hours in amber. Choice at the top right: **Auto** (follows Home Assistant's dark or light mode), **Sombre** or **Clair**, remembered in the browser.

## 0.4.0-beta15

- **Tomorrow's colour as soon as RTE announces it**: the meter only receives tomorrow's colour from Enedis at 8 pm (and sometimes not at all). The new "Tomorrow's colour announced by RTE" option (an entity with tomorrow's Tempo colour) provides it from about 10:40 am, shown as "Blanc (annonce RTE)". The meter's colour takes priority as soon as it arrives. The announcement is only used if the entity was updated the same day, and from 6 am to midnight.

## 0.4.0-beta14

- **Entering bill prices** (Contract tab, "Saisie manuelle d'une grille"):
  - each dated grid can carry the six kWh prices, the **monthly subscription**, or both (for example a subscription change alone);
  - **prices excl. VAT, as on the bill**: the add-on adds the excise duty and VAT in force on the start date, and the monthly CTA to the subscription. It shows the incl.-VAT prices used;
  - the grid list shows each one's subscription; "Reprendre" copies it, "Supprimer" removes the grid and its subscription.
- **Subscription prorated by day** when it changes during a month (Monthly, billing detail).
- **Historical tax rates** prefilled: excise from 0.1 c€/kWh (2022) to 3.085 c€/kWh (February 2026), and 5.5 % VAT on the subscription until 31 July 2025. Costs calculated from excl.-VAT prices and the tax breakdown are correct over the whole history.

## 0.4.0-beta13

- Add-on **icon and logo** (`icon.png`, `logo.png`), shown in the store and on the add-on page under HAOS.

## 0.4.0-beta12

- **EDF history import** (Status tab): drop the "Télécharger mes données" archive from the EDF customer area (`mes-donnees-elec-….zip`) as is, or its CSVs. It contains up to 3 years of history, from before the ZLinky.
  - **Curve**: the Enedis half-hourly curve rebuilds the Tempo registers, half-hour by half-hour. Each day's colour comes from the EDF registers, and off-peak hours are Tempo's (10 pm – 6 am).
  - **Before the curve** (EDF only provides 2 years), one reading per day taken from the EDF registers, accurate to the kWh.
  - **Days where the curve is missing**: filled in with the EDF registers.
  - **Seamless join** with the first ZLinky reading, whose data is never replaced. A new import replaces the previous one.
  - **After the import**, everything is recalculated (days, costs, 30-min curve, EDF max power), and Energy statistics and exports restart from the beginning.
  - **Report** and check against `ma-conso-quotidienne` (rounded to the kWh). On a real 3-year archive: average difference of 0.33 kWh per day, and a 2025 total identical to EDF's.

## 0.4.0-beta11

- **Estimated bill breakdown** (Monthly page), as on the bill: energy excl. VAT (supply and delivery), electricity excise duty, subscription excl. VAT (CTA included) and VAT, with their share and the total incl. VAT. Amounts cover the chosen billing period, from its start day to yesterday. Since prices include VAT, these taxes are already in the total.
- **Dated tax rates** (`taux_taxes` table, migration 005): excise in c€/kWh excl. VAT, VAT on consumption and on the subscription, adjustable on the Monthly page. By default, the values of the EDF grids at 15 September 2026: excise 3.062 c€/kWh excl. VAT, VAT 20 %.

## 0.4.0-beta10

- **Export for JC144's offer comparator** ([EDF_Simulateur_Prix](https://github.com/JC144/EDF_Simulateur_Prix)): 30-min curve tab, "Télécharger le CSV" button, over a period of your choice. The `conso-courbe-30min_<PRM>_<start>-<end>.csv` file uses exactly the format of its Enedis export script: local time at the end of each half-hour, average power in W. The simulator recognises it by its name, with no setting.
  - **Complete days only**, always 48 lines, because the simulator deduces the step from the number of points in the day. At clock changes, half-hours that do not exist are 0 W, and those that exist twice are merged: the day's energy is preserved.

## 0.4.0-beta9

Catalogue fix:
- **Catalogue**: the two Enercoop "FlexiWatt Nuit & Week-end" grids (26/02/2026 and 01/08/2026) change from type `HC_HP` to `HC_NUIT_WEEKEND`, with weekend prices equal to the HC price. Before, the weekend was counted as peak hours, whereas this offer bills it entirely as off-peak.
- **Check**: a warning flags a type inconsistent with the offer name: a name suggesting weekends without a weekend type, or a Flex option filed as SEASONAL. In AI mode, such an offer is unticked by default.

## 0.4.0-beta8

- **Exports tab**: sending to **InfluxDB** (1.8: database and user; 2.x: organisation, bucket and token) and to **VictoriaMetrics** (`db` label, optional Basic Auth), in "line protocol" format.
  - **Data of your choice**: days (kWh per colour and rate, costs, max power), hours (per colour and rate) and 30-min curve. Measurements: `linky_tic_jour`, `linky_tic_heure`, `linky_tic_courbe`.
  - **Automatic sending** at the chosen frequency (15 min minimum): the whole history the first time, then the last 3 days on each pass.
  - **Buttons**: test connection, export now, resend everything, view existing metrics.
  - **Secrets**: passwords and tokens are never sent back to the interface.
- **Read-only Grafana access** to PostgreSQL: `grafana_password` option (user `grafana_ro`, database `linky_tic`, port 5432 to set in Network). The internal `etat` table, which holds the export secrets, stays closed.
- **Port 8100**: direct access to the interface bypassing ingress, without a password. Disabled by default (Network section).

## 0.4.0-beta7

- **Off-peak and peak hours from the meter**: the rate (HC or HP) and colour of each half-hour come from the register that actually increased, no longer from Tempo hours (10 pm – 6 am). The 30-min curve, its grey background and the sensor's `curves` attribute therefore follow the time slots programmed by Enedis in the Linky, including the seasonal slots of the off-peak hours reform. Tempo hours are now only a fallback, for a half-hour with no measured consumption. Daily HC/HP kWh and costs already came from the registers: they do not change.

## 0.4.0-beta6

- **FLEX offer type** (EDF Flex option): each day's category (Normal, Sobriety, Bonus) is set day by day, like Tempo, with six prices (`flex_<normal|sobriete|bonus>_<hc|hp>`). Filing it as SEASONAL (low and high season) would not reflect how it works and would leave no room for Bonus days. The type is recognised by the check and shown in the Offers tab. The AI mode prompt asks to use it and reserves SEASONAL for true calendar seasons. A FLEX offer can be viewed but not yet applied to cost calculation: that will first require TIC readings from a meter on the Flex option.
- Catalogue shipped with the add-on updated: 211 grids, with contribution no. 1 (EJP and three EDF Vert Électrique offers).

## 0.4.0-beta5

- **Mon offre** (Contract tab): all of the supplier's active offers are listed, in two groups. "Offres Tempo" can be applied; "Autres offres" can only be viewed. For any offer, you can choose the power and see its prices and history. Before, only Tempo offers appeared: for suppliers without Tempo, the list only contained "aucune offre Tempo" and the power stayed empty.
- The "Appliquer cette offre" button is greyed out when the offer cannot apply to a Tempo meter, with the explanation below. The meter's power stays preselected when you change supplier.

## 0.4.0-beta4

- **Source of each grid**: the source of a contribution (links to the official grids, date of reading) is carried by each of the added grids. It no longer replaces the source of the supplier's whole file, which until then kept the mention of its other grids. The Offers tab shows it under each offer, with clickable links.

## 0.4.0-beta3

Catalogue contributions, after a first real test (issue no. 1 of the linky-tic-offres repository):
- **One checkbox per offer** in the check report. "Appliquer chez moi" and "Proposer au catalogue commun" only keep ticked offers; their buttons show the number kept. By default, already known offers and suspicious ones are unticked and marked ⚠️ (isolated price on one power, ignored fields, HC/HP swapped, decreasing subscription). No more need to edit the JSON by hand to exclude an offer.
- **Grouped warnings**: the same message for several powers of an offer fits on one line, for example "Zen Estival, 3, 6, 9 … 36 kVA (9 powers): ignored fields …". The public repository report does the same, and now shows the "Reprises de la grille existante" column.

## 0.4.0-beta2

Catalogue contributions: findings from a real AI answer (Manus, EDF offers).
- **A contribution never removes a power any more.** A grid giving fewer powers than the existing grid, for example only 3 and 6 kVA because the others are "being phased out" for new subscriptions, keeps the missing powers with their current prices. Before, the merge deleted them, although existing customers still pay them. The check names these powers, and the table shows a "Reprises de la grille existante" column.
- **Stronger check**: it flags an isolated price on a single power when the others share the same value (probable copy error), and a subscription that decreases as power increases.
- **"Déjà connue"**: a grid with the same powers and prices is recognised as such, even if the AI added a "warning" to it.
- **AI mode prompt**: it specifies never to remove a power still being paid, and not to invent a field for an offer that has more prices than its type allows ("super off-peak" hours).

## 0.4.0-beta1

Choice of supplier and offer, and contributions to the shared catalogue.
- **Offer catalogue**: 15 suppliers and 207 grids, with history. It is published in the public [linky-tic-offres](https://github.com/Marlboro62/linky-tic-offres) repository. It is shipped with the add-on and downloaded once a day (`url_catalogue` option).
- **Contract tab, "Mon offre"**: choice of supplier, offer and power (the meter's by default). The add-on applies the prices and subscription of each period, history included, then recalculates all costs. For a renamed offer (Tarif Bleu → Tempo at EDF), the previous grids are carried over. As the meter is on Tempo, only Tempo offers apply.
- **Dated subscription** (`abonnement` table): the Monthly page uses the offer's, otherwise the one entered with the instalment.
- **Offers tab**: browse the catalogue by supplier and type, ended grids included.
- **AI mode**: prompt in the catalogue format, with the offers already known. The pasted JSON is checked (types, fields, plausible prices, HC more expensive than HP) and compared with the catalogue. You can then:
  - **Appliquer chez moi**: immediate addition to the local catalogue, reversible;
  - **Proposer au catalogue commun**: prefilled issue on the public repository, validated by a moderator.

## 0.3.0

New **Monthly** page: the summary of each month of the billing period, compared with the instalment taken by the supplier.
- Instalment and monthly subscription incl. VAT entered on the page, with the first month concerned (new schedule: new line). They are stored in the database (`mensualite` table).
- For each month: days of data, kWh (HC/HP), Blue/White/Red days, consumption cost, subscription, total, instalment, difference, running balance.
- Status: **Économie** (total at least 5 % below the instalment), **Normal**, **Dépassement** (more than 5 % above).
- An incomplete month, or the current month, is estimated pro rata from the known days.
- Balance to date and estimated adjustment at the end of the period (months to come at the average cost of known months).
- The period follows the "period start" of the Consumption page (for example 13/10).

## 0.2.0

New **Consumption** page, in kWh or euros (toggle at the top of the page):
- one card per year, or per period from a chosen date (for example 13/10 for a bill from 13 October to 12 October), with the change vs. the same period of the previous year, HC/HP, daily average or average kWh price;
- HC/HP and Tempo colour split for the chosen period (days, HC, HP, total, share);
- monthly comparison per calendar year (bars) and monthly trend per period (lines);
- HC/HP per month over a rolling 12 months, or the previous 12 months;
- maximum power peaks per year, with the subscribed power.

Charts: rounded gridlines.

## 0.1.2

- Tempo colours: an STGE or LTARF value republished when the ZLinky comes back (after "unavailable" or "unknown") no longer sets the day's colour. According to the ZLinky documentation, STGE, LTARF and SMAXSN-1 are read-only (not reportable): Home Assistant may then republish a value from the previous day.

## 0.1.1

- Max power: calculated from SMAXSN. The ZLinky does not republish SMAXSN-1, which can stay frozen for several days (4160 VA from 6 to 8 December, whereas the maximum on the 6th was 5790 VA); it is now only a fallback, for a day with no SMAXSN reading, and only if it has changed.
- At startup, the max power calculated in 0.1.0 is cleared and all days are recalculated (full import restarted, without duplicates).
- Dashboard: no more lone "·" at the end of a line when the one-year change is unknown.

## 0.1.0

First version.

- Reading of LiXee ZLinky (ZHA) entities through the Home Assistant WebSocket API, in real time.
- Import of the Home Assistant history on first startup (register statistics, detailed history), then catch-up at each restart.
- Built-in PostgreSQL database in `/data`, never purged.
- HC/HP days per Tempo colour, Tempo colours (STGE, LTARF, registers), costs with a dated price grid, max power with its time, 30-min curve (CCASN).
- Sensor for the content-card-linky-new card.
- External statistics for the Energy dashboard.
- Web interface in French through ingress.
