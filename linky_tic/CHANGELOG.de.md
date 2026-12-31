# Änderungsprotokoll

🇫🇷 [Français](CHANGELOG.md) · 🇬🇧 [English](CHANGELOG.en.md) · 🇩🇪 **Deutsch** · 🇪🇸 [Español](CHANGELOG.es.md) · 🇷🇺 [Русский](CHANGELOG.ru.md) · 🇸🇦 [العربية](CHANGELOG.ar.md)

## 2.3.0-beta12

- **Zigbee2MQTT, zwei Linky-TIC-Installationen**: Lasen beide den ZLinky über denselben MQTT-Broker, trennten sie sich gegenseitig und Messwerte fehlten. Jede hat jetzt ihren eigenen Verbindungsnamen.

## 2.3.0-beta11

- **Linky im historischen Modus**: Die maximale Tagesleistung wird jetzt wie im Zähler über etwa 2 Minuten geglättet. Sie liegt nun nahe am Wert von Enedis; vorher trieb eine kurze Spitze sie hoch. Bereits gespeicherte Tage ändern sich nicht.

## 2.3.0-beta10

- **Aktueller Tarif**: oben auf dem Bildschirm ausgeschrieben (« Toutes les heures », « Heures creuses »…) statt als Zählercode wie „TH..“.

## 2.3.0-beta9

- **Eingefrorene Momentanleistung**: Ändert sie sich nicht mehr, obwohl die kWh weiterlaufen, meldet das Add-on dies und rät, den ZLinky neu zu konfigurieren.

## 2.3.0-beta8

- **Maximale Tagesleistung**: Sie blieb leer, wenn der Zähler einen alten Wert stehen ließ. Sie wird nun auch in diesem Fall geschätzt.
- **EDF-Import**: Er füllt auch die Lücken der Halbstundenkurve (ZLinky aktualisiert oder neu gestartet), ohne echte Messwerte oder die Tagessumme zu ändern.

## 2.3.0-beta7

- **Linky im Modus „historique“**: Drehstrom wird automatisch erkannt, und die Höchstleistung des Tages wird aus der Momentanleistung geschätzt.
- **ZLinky v18**: Bei Nebenzeit- und Tempo-Verträgen drängt das Add-on nicht mehr zu dieser Version und weist auf das bei LiXee gemeldete Einfrieren hin.

## 2.3.0-beta6

- **ZLinky-Version**: Nach einem Firmware-Update konnte das Add-on noch die alte Version anzeigen. Es liest jetzt auch die Update-Entität von Home Assistant.
- **Höchstleistung von gestern**: Der Wert 0 eines gerade installierten ZLinky gilt nicht mehr als Maximum.

## 2.3.0-beta5

- **Saldo und Nachzahlung**: Beginnt der Abrechnungszeitraum nicht am Monatsersten, werden die Kosten der letzten Tage jetzt abgezogen. Vorher war der Saldo zu günstig.
- **Vertragsleistung**: Ein in Ampere gesendeter Wert (60 A einphasig, 20 A dreiphasig) wird in kVA umgerechnet.

## 2.3.0-beta4

- **Kachel „Gestern“**: Sie zeigt jetzt immer den Vortag, auch wenn er unvollständig ist, und weist darauf hin. Vorher zeigte sie den letzten vollständigen Tag.
- **Tagessumme**: Ein unvollständiger Tag (Installation des ZLinky, Ausfall…) lässt sich unter « Corriger la base » mit dem Wert von Enedis korrigieren. Die Korrektur kann entfernt werden.

## 2.3.0-beta3

- **ZLinky-Firmware**: Die installierte Version steht oben auf der Seite. Ein Fenster informiert Sie, wenn LiXee eine neue stabile Version veröffentlicht. Das Update wird in Zigbee2MQTT oder ZHA gestartet: Linky TIC verändert Ihren ZLinky nie.

## 2.3.0-beta2

- **Umzug**: Geben Sie Ihr Einzugsdatum im Reiter **Consommation › Années** ein („J'habite ici depuis le“). Vor diesem Tag wird nichts gezählt, erwartet oder geschätzt. Bisher wurde der erste Monat als voller Monat geschätzt.
- **Dreiphasiger Zähler**: Die aus Zigbee2MQTT gelesene Momentanleistung ist jetzt die aller drei Phasen, nicht nur der ersten. Eine Empfehlung zur Anschlussleistung entfällt: Der ZLinky liefert nur das Maximum jeder einzelnen Phase. Ihre kWh und Kosten waren bereits richtig.

## 2.3.0-beta1

- **MyElectricalData-Verlauf**: Übernehmen Sie frühere Jahre als Tagessummen unter **Réglages › Données et sauvegardes**. Wählen Sie eine Sicherung des Add-ons (`.tar`, unverschlüsselt) oder seine Datenbank (`cache.db`, `myelectricaldata.db`), oder fügen Sie ein Jahr ein. Ein einzelnes Jahr lässt sich entfernen. Ihre gemessenen Tage ändern sich nie.
- **Hilfe und Kontakt** (**Réglages**): ein Problem melden, eine Idee vorschlagen oder eine Frage stellen.
- **Kein Wert vom ZLinky**: Sind die Entitätsnamen oder das Topic falsch, meldet es die Oberfläche („À configurer“).
- **Große Dateien**: Über das Home-Assistant-Menü werden Uploads über 16 MB nicht mehr abgelehnt.
- Enthält alle Korrekturen der stabilen Version 2.2.3.

## 2.2.0-beta32

- **Seite Tempo et réseau**: Das Datum steht neben « Aujourd'hui » und « Demain », und vor 6 Uhr nennt die Kopfzeile den folgenden Tag (« Jusqu'à 6 h … → Ven. 25 … »). Bei einer noch nicht veröffentlichten Farbe steht « annoncé vers 10 h 30 ».

## 2.2.0-beta31

- **Seite Appareils**: Die Auswahlliste zeigt die Geräte in alphabetischer Reihenfolge.

## 2.2.0-beta30

- **Startseite**: Französische Feiertage und ihr Vortag werden unter der Begrüßung angezeigt (« Veille de Noël », « Joyeux Noël ! »).
- **Kopfzeile auf dem Handy**: Sie bleibt dreizeilig, solange die Farbe des nächsten Tages noch nicht bekannt ist (« à venir »).

## 2.2.0-beta29

- **Kopfzeile auf dem Handy**: drei an der Bildschirmbreite ausgerichtete Zeilen statt vier.
- **Seite Appareils auf dem Handy**: Namen werden in den früheren Zeiträumen nicht mehr mitten im Wort getrennt.

## 2.2.0-beta28

- **Gerätediagramm**: Das Datum wird jetzt auch bei mehr als 40 Tagen angezeigt.

## 2.2.0-beta27

- **Seite Appareils neu geordnet**: drei Reiter (Vertrag, Kalenderjahr, freier Zeitraum), die Geräteliste neben dem Diagramm und die vollständige Tabelle zum Aufklappen.
- **Gerätediagramm**: über einen langen Zeitraum nach Monaten, dann die Tage eines Monats, dann die Stunden eines Tages; in kWh oder in Euro.

## 2.2.0-beta26

- **Seite Appareils auf dem Handy**: Die Tabellen passen auf den Bildschirm, mit einer Tempo-Farbe pro Zeile.

## 2.2.0-beta25

- **Seite Appareils, Tempo-Vertrag**: Die Kosten jeder Farbe (Blau, Weiß, Rot) stehen unter der Neben- und Hauptzeit jedes Geräts, und eine Tabelle zeigt kWh und Kosten der sechs Tarife für das gewählte Gerät.

## 2.2.0-beta24

- **Seite Appareils, SQL-Sicherung**: Neben dem Herunterladen können Sie sie jetzt an Ihre Ziele senden (NAS, WebDAV, Festplatte…). Sie heißt nun `linky_tic_appareils_…`, und diese Kopien werden getrennt gezählt: Sie ersetzen Ihre automatischen Sicherungen nicht.

## 2.2.0-beta23

- **Seite Appareils, freier Zeitraum**: Mit der Schaltfläche **Remettre à zéro** (Zurücksetzen) zählt er ab jetzt neu, ohne „Mon contrat“ oder „Année civile“ zu ändern. Nichts wird gelöscht: Sie können weiterhin Daten wählen oder es rückgängig machen.

## 2.2.0-beta22

- **Seite Appareils**: Über eine Auswahlliste oberhalb der Diagramme wechseln Sie von einem Gerät zum anderen, ohne zur Tabelle zurückzukehren.

## 2.2.0-beta21

- **Einfachere Seite Appareils**: Sie berechnet nur noch Ihren eigenen Vertrag. Für jedes Gerät: kWh und Kosten in der Nebenzeit, in der Hauptzeit und die Summe. Der Vergleich mit anderen Angeboten bleibt unter **Budget**.

## 2.2.0-beta20

- **Zwei Zähler pro Gerät**: Die Seite **Consommation › Appareils** zeigt den Zähler Ihres Vertrags und darunter den des Kalenderjahres. Dieser läuft vom 1. Januar bis 31. Dezember und wird jeden 1. Januar von selbst zurückgesetzt, ganz ohne Einstellung; die Summen des abgelaufenen Jahres bleiben erhalten.

## 2.2.0-beta19

- **Zähler pro Gerät**: Die Seite **Consommation › Appareils** kann kWh und Kosten jedes Geräts ab einem Datum Ihrer Wahl summieren. Der Zähler wird per Klick, an einem geplanten Datum (zum Beispiel am 1. Januar) oder jedes Jahr am Jahrestag Ihres Vertrags auf null gesetzt. In Home Assistant wird nichts gelöscht, und der freie Zeitraum bleibt verfügbar.
- **Frühere Zeiträume**: Bei jedem Zurücksetzen werden die Summen aller Geräte in der Datenbank des Add-ons aufbewahrt. Ein manuelles Zurücksetzen lässt sich rückgängig machen. Die Schaltfläche **Sauvegarde SQL** lädt die gesamte Datenbank herunter, mit diesen Summen und dem laufenden Zeitraum.
- **Neben- und Hauptzeit pro Vertrag**: Für Tempo und HC/HP zeigt jedes Gerät kWh und Kosten in der Nebenzeit (HC) und Hauptzeit (HP). Das Angebot Base mit Einheitstarif behält einen einzigen Betrag.

## 2.2.0-beta18

- **Zu hohe Gesamtproduktion**: Fällt der Zähler der Module kurz auf null (zum Beispiel eine Summe nicht verfügbarer Sensoren), kann Home Assistant seinen ganzen Stand als Produktion zählen. Das Add-on verwirft diese für ein Haus unmöglichen Stunden jetzt und meldet sie im Protokoll.

## 2.2.0-beta17

- **Menü Production**: Die Solarproduktion verlässt das Menü Logement und bekommt ein eigenes Menü mit vier Seiten: **Résumé** (Übersicht mit der Aufteilung in selbst genutzten, eingespeisten und gekauften Strom), **Années** (Jahre), **Mois** (Monate, in kWh oder Ersparnis) und **Jours** (Tage). Es erscheint nur, wenn eine Produktion erfasst wird.
- **Anklickbare Legende**: Ein Klick auf „Production“ oder „Export“ im Produktionsdiagramm blendet diese Reihe aus und zeigt die andere in ihrem eigenen Maßstab.
- **Gesamtproduktion**: Fällt der Zähler der Module ab und kehrt innerhalb von drei Stunden zu seinem Wert zurück, zählt der Anstieg nicht mehr als Produktion.

## 2.2.0-beta16

- **Neuerungen nach einem Update unsichtbar**: Manche Browser oder Proxys behielten das alte Skript der Oberfläche zur neuen Seite. Solarproduktion oder Versionsblase konnten dann ohne Meldung fehlen. Jede Version lädt jetzt ihre eigenen Dateien.

## 2.2.0-beta15

- **Zählernummer in den Protokollen verborgen**: Die PRM wird durch eine zufällig auf Ihrer Installation erzeugte Ersatznummer ersetzt, die mit `00000` beginnt. Sie können Ihre Protokolle teilen, ohne sie zu schwärzen. Unter **Réglages › Compteur** zeigt die Schaltfläche **Afficher le vrai** bei Bedarf Ihre echte Nummer. Sensoren und Exporte behalten die echte Nummer, ebenso ältere Protokollzeilen.

## 2.2.0-beta14

- **Farbige Version**, wie in der stabilen Version 2.1.4: Die Version steht oben in einer Blase, nach „En ligne“, **grün**, wenn das Add-on aktuell ist, **orange** bei einer Version Rückstand, **rot** ab zwei. Die Beta zählt neuere Betas und stabile Versionen.
- **Solarproduktion fehlte nach einem Start**: Wurde die Seite Production vor der Verbindung mit Home Assistant geöffnet, zeigte sie mehrere Minuten nur die Einspeisung. Sie aktualisiert sich jetzt von selbst.
- **Klarere Seite Production**: Erscheinen Ihre Module nicht, nennt die Seite den Grund (Verbindung läuft, Lesen fehlgeschlagen oder kein Modul angegeben).

## 2.2.0-beta13

- **Solarer Eigenverbrauch**, wie in der stabilen Version 2.1.1: Die Seite **Production** zeigt, was Ihre Module erzeugen, was ins Netz geht und was Sie selbst verbrauchen, mit Eigenverbrauchsquote, Anteil am Bedarf und Ersparnis in Euro.
- **Seite Appareils mit Solaranlage**: Ein mit Sonnenstrom betriebenes Gerät wird nicht mehr verworfen, weil es mehr verbraucht, als der Linky gezählt hat.
- **Sichtbare Version**: Die Versionsnummer steht neben dem Namen „Linky TIC“, auch auf der Anmeldeseite. Die Beta trägt zusätzlich das Etikett **BÊTA**: keine Verwechslung mehr, wenn beide installiert sind.

## 2.2.0-beta12

- **Geräteseite optional**: Sie ist jetzt standardmäßig ausgeblendet. Zum Anzeigen aktivieren Sie `page_appareils` in der Konfiguration des Add-ons und starten es neu.

## 2.2.0-beta11

- **Seite Appareils: kein „ohne Verbrauch“ mehr bei einem funktionierenden Gerät.** Bleibt sein Zähler auf 0, werden kWh und Kosten aus der gemessenen Leistung geschätzt und mit **≈** gekennzeichnet. Sobald der Zähler weiterläuft, gilt wieder sein echter Wert.
- **Geräte ohne jeden Verbrauch**: Die Seite zeigt ihren Zustand, verbunden oder nicht, ein oder aus, und ihre aktuelle Leistung.

## 2.2.0-beta10

- **Warnung „ZLinky stumm“: keine Fehlalarme mehr.** Sie wird erst nach 15 Minuten ohne Wert vom Zähler gesendet: Ein Neustart von Home Assistant oder Mosquitto löst sie nicht mehr aus. Die angezeigte Uhrzeit ist jetzt die Pariser Zeit (sie ging ein bis zwei Stunden nach).

## 2.2.0-beta9

- **Seite Appareils: Echter Verbrauch wird nicht mehr ausgelassen, wenn der Linky-Wert verspätet eintrifft.** Das Gerät wird jetzt auch mit dem Verbrauch des Hauses in der Stunde davor und danach verglichen.

## 2.2.0-beta8

- **Neue Seite Consommation › Appareils**: Verbrauch und Kosten jedes von Home Assistant erfassten Geräts (Warmwasserspeicher, Steckdosen, Schutzschalter…), Tag für Tag und Stunde für Stunde, in den Tarifen Tempo, HC/HP und Base. CSV-Export.
- **Keine Einrichtung nötig**: Die Seite übernimmt die „Einzelnen Geräte“ aus dem Energie-Dashboard von Home Assistant, mit ihrem Verlauf.
- **Falsche Sprünge werden ausgelassen**: Nach einem Stromausfall kann eine Steckdose ihre ganze Summe in einer Stunde melden. Eine Stunde, in der ein Gerät mehr als das ganze Haus verbraucht, wird nicht gezählt, und die Seite weist darauf hin.

## 2.2.0-beta7

- **Exporte: immer mit der Zählernummer.** Startete das Add-on, während Home Assistant gestoppt war, konnte VictoriaMetrics den ganzen Verlauf ohne Nummer erhalten und dann noch einmal mit Nummer. Die zuletzt gelesene Nummer wird jetzt gespeichert.
- **Effacer et tout renvoyer** (VictoriaMetrics) entfernt auch die Punkte, die ältere Versionen ohne Zählernummer gespeichert haben. Falls Sie es schon mit Beta 6 benutzt haben, führen Sie es noch einmal aus.

## 2.2.0-beta6

- **VictoriaMetrics: richtige Summen.** Bei jedem Export blieb eine Kopie der letzten 3 Tage erhalten, was die Summen erhöhte. Jeder Punkt wird jetzt nur einmal gesendet, sobald er abgeschlossen ist; die Tagessumme kommt am nächsten Tag gegen 1 Uhr.
- **Einmal nötig, wenn Sie VictoriaMetrics nutzen**: Réglages › Exports › **Effacer et tout renvoyer**, um die gespeicherten Kopien zu entfernen. Das Löschen ist endgültig: Punkte, die älter sind als der Verlauf des Add-ons, gehen verloren.
- **Tempo-Farbe nach einem Neustart von Home Assistant**: Eine alte, sofort ersetzte Nachricht des Zählers konnte dem Tag einige Minuten lang eine falsche Farbe geben. Sie wird ignoriert.

## 2.2.0-beta5

- **Veröffentlichung direkt beim Start**: Sensoren, Statistiken und MQTT-Export werden gleich nach dem Nachholen gesendet, statt erst nach 5 Minuten. Der MQTT-Export läuft nicht mehr unter „inconnu“, bevor der Zähler gelesen wurde.
- **Zwei Linky TIC gleichzeitig**: Veröffentlicht ein anderes Add-on denselben Zähler über MQTT, zum Beispiel stabile Version und Beta, erscheint eine Warnung.
- **Export ohne Versand**: Ein aktivierter, aber falsch eingestellter oder fehlgeschlagener Export zeigt einen gelben Punkt auf Réglages, mit dem Grund.

## 2.2.0-beta4

- **Zwei Menüs zur Wahl**: oben mit Reitern oder links mit allen Seiten. Die Schaltfläche liegt links neben der für das Design, und jeder Browser behält seine Wahl.
- **Neu geordnete Seiten**: Accueil, Consommation, Budget, Tempo et réseau, Logement und Réglages. Der frühere Reiter État ist nun in Réglages aufgeteilt: Compteur, Alertes, Données et sauvegardes, Accès.
- **Kürzere Seiten**: Lange Tabellen und selten genutzte Einstellungen sind eingeklappt, der Vergleich zeigt zuerst die 15 günstigsten Angebote und Ihres.
- **Smartphone**: Die Seiten Bilan mensuel und Mon offre laufen nicht mehr über den Rand.

## 2.2.0-beta3

- **Energielabel: gemessenes Warmwasser**. Wenn Sie den tatsächlichen Verbrauch Ihres Warmwasserspeichers kennen, geben Sie ihn in kWh pro Jahr ein: Er ersetzt die Schätzung pro Bewohner. Das Feld ist optional.

## 2.2.0-beta2

- **Energielabel: Petroleumofen**, als Haupt- oder Zusatzheizung, mit der Menge in Litern pro Jahr. Die Seite weist darauf hin, dass ein echter DPE einen mobilen Ofen ignoriert und die eingebaute Heizung zugrunde legt.

## 2.2.0-beta1

- **Geschätztes Energielabel** (**Mes données › Étiquette énergie**): eine Note von A bis G aus den letzten 12 Monaten Verbrauch, der Wohnfläche, der Heizung (Strom, Wärmepumpe, Holz, Gas, Öl…) und dem Warmwasser. Offizielle französische DPE-Skala, aber **kein DPE**.
- **Wohin Ihr Strom geht**: geschätzter Anteil von Heizung, Warmwasser und Rest, im Vergleich zu den Vorjahren.

## 2.2.4

- **Umzug**: Geben Sie Ihr Einzugsdatum im Reiter **Consommation** ein („J'habite ici depuis le“). Vor diesem Tag wird nichts gezählt, erwartet oder geschätzt. Bisher wurde der erste Monat als voller Monat geschätzt.
- **Dreiphasiger Zähler**: Die aus Zigbee2MQTT gelesene Momentanleistung ist jetzt die aller drei Phasen, nicht nur der ersten. Eine Empfehlung zur Anschlussleistung entfällt: Der ZLinky liefert nur das Maximum jeder einzelnen Phase. Ihre kWh und Kosten waren bereits richtig.

## 2.2.3

- **MyElectricalData, ein einzelnes Jahr entfernen**: Wählen Sie in der Importkarte das zu entfernende Jahr oder alle. Nützlich, wenn das erste Jahr nur wenige Tage enthält. Ihre gemessenen Tage ändern sich nicht.

## 2.2.2

- **MyElectricalData aus einer Sicherung**: Wählen Sie direkt die Home-Assistant-Sicherung des Add-ons MyElectricalData (`.tar`, unverschlüsselt). Linky TIC findet darin selbst die Datenbank, Version 1 oder 2. Für Version 2 war das nötig: Ihre Datei liegt in einem privaten Ordner, den keine Freigabe zeigt.

## 2.2.1

- **MyElectricalData, alle Jahre auf einmal**: Wählen Sie die Datenbankdatei, `cache.db` (Version 1) oder `myelectricaldata.db` (Version 2), unter **Système › État › Importer l'historique MyElectricalData**. Die Datei wird gelesen und dann gelöscht, nur die Tagessummen werden übernommen.
- **Ein Jahr einfügen** bleibt möglich. Der kleine Pfeil in MyElectricalData kopiert nichts, wenn die Seite über `http://` geöffnet ist: Verwenden Sie dann die Datei.
- **Große Dateien**: Über das Menü von Home Assistant wurden Uploads über 16 MB abgelehnt (Wiederherstellung, Importe). Das ist behoben.

## 2.2.0

- **Verlauf aus MyElectricalData**: Übernehmen Sie die von MyElectricalData gespeicherten Jahre. Kopieren Sie dort ein Jahr mit dem kleinen Pfeil auf seiner Karte und fügen Sie es unter **Système › État › Importer l'historique MyElectricalData** ein.
- **Ihre Messwerte ändern sich nie**: Nur Tage ohne jede Messung werden gefüllt, und alles lässt sich mit einem Klick entfernen. Mit der Option Base werden die Kosten mit Ihren Preisen berechnet. Bei HC/HP (Neben-/Hauptzeit) und Tempo ist nur die Tagessumme bekannt.
- **Abweichung angezeigt**: Nach dem Import vergleicht die Seite die bereits gemessenen Tage mit MyElectricalData und zeigt fehlende oder zusätzliche kWh an.

## 2.1.7

- **Zu hohe Gesamtproduktion**: Fällt der Zähler der Module kurz auf null (zum Beispiel eine Summe nicht verfügbarer Sensoren), kann Home Assistant seinen ganzen Stand als Produktion zählen. Das Add-on verwirft diese für ein Haus unmöglichen Stunden jetzt und meldet sie im Protokoll.
- **Gesamtproduktion**: Fällt der Zähler der Module ab und kehrt innerhalb von drei Stunden zu seinem Wert zurück, zählt der Anstieg nicht mehr als Produktion.
- **Anklickbare Legende**: Ein Klick auf „Production“ oder „Export“ im Produktionsdiagramm blendet diese Reihe aus und zeigt die andere in ihrem eigenen Maßstab.

## 2.1.6

- **Neuerungen nach einem Update unsichtbar**: Manche Browser oder Proxys behielten das alte Skript der Oberfläche zur neuen Seite. Solarproduktion oder Versionsblase konnten dann ohne Meldung fehlen. Jede Version lädt jetzt ihre eigenen Dateien.

## 2.1.5

- **Zählernummer in den Protokollen verborgen**: Die PRM wird durch eine zufällig auf Ihrer Installation erzeugte Ersatznummer ersetzt, die mit `00000` beginnt. Sie können Ihre Protokolle teilen, ohne sie zu schwärzen. Unter **Système › État** zeigt die Schaltfläche **Afficher le vrai** bei Bedarf Ihre echte Nummer. Sensoren und Exporte behalten die echte Nummer, ebenso ältere Protokollzeilen.

## 2.1.4

- **Solarproduktion fehlte nach einem Start**: Wurde die Seite Production vor der Verbindung mit Home Assistant geöffnet, zeigte sie mehrere Minuten nur die Einspeisung. Sie aktualisiert sich jetzt von selbst.
- **Klarere Seite Production**: Erscheinen Ihre Module nicht, nennt die Seite den Grund (Verbindung läuft, Lesen fehlgeschlagen oder kein Modul angegeben).

## 2.1.3

- **Farbige Version**: Die Version steht oben in einer Blase, nach „En ligne“, **grün**, wenn das Add-on aktuell ist, **orange** bei einer Version Rückstand, **rot** ab zwei. Details unter **Système › État**. Die Versionsliste wird alle 6 Stunden von GitHub gelesen; ohne Internet bleibt die Blase grau.

## 2.1.2

- **Sichtbare Version**: Die Versionsnummer steht neben dem Namen „Linky TIC“, auch auf der Anmeldeseite. Die Beta trägt zusätzlich das Etikett **BÊTA**: keine Verwechslung mehr, wenn beide installiert sind.

## 2.1.1

- **Solarer Eigenverbrauch**: Die Seite Production zeigt jetzt, was Ihre Solaranlage erzeugt, was ins Netz geht und was Sie selbst verbrauchen, mit Eigenverbrauchsquote, Anteil am Bedarf und Ersparnis in Euro. Ein Diagramm zeigt pro Tag die Erzeugung über null und die Einspeisung darunter.
- **Einstellung**: Die Solarmodule des Energie-Dashboards von Home Assistant werden automatisch übernommen; andernfalls geben Sie ihren Energiezähler (kWh) in der neuen Option `entite_production` an. Die Einspeisung bleibt die Option `entite_eait`.
- **Ohne Einspeisevertrag** fragt die Seite nicht mehr nach einem Vergütungstarif, und kleine Werte im Diagramm werden mit Nachkommastellen angezeigt.

## 2.1.0

- **Optionales Passwort**: Unter **Système › État › Accès à l'interface** schützen Sie den Zugriff ohne Home Assistant (Docker, Proxmox, Port 8100). Standardmäßig aus; aus Home Assistant wird nie danach gefragt. Mit den YAML-Sensoren kopieren Sie deren Text nach dem Aktivieren erneut.
- **Kommende rote Tempo-Tage**: Anzahl der bis Monatsende noch fälligen roten Tage und mögliche Tage, nach den CRE-Regeln für den Winter 2026-2027 (6 rote Tage bis Ende Dezember, 13 bis 19 bis Ende Januar…).
- **Telefon**: Der Tab État läuft nicht mehr über den Rand.

## 2.0.4

- **YAML-Sensoren ohne Ihre Zählernummer**: Der zu kopierende Text enthält die PRM nicht mehr und kann gefahrlos geteilt werden. Ein bereits eingefügter alter Text funktioniert weiter. Beim Ersetzen werden die Sensoren neu angelegt: Löschen Sie dann die alten.
- **Präfix erklärt**: Mit nur einem Zähler muss nichts geändert werden.

## 2.0.3

- **Laufender Tag live**: Verbrauch und Kosten des Tages stiegen nur in ganzen Stunden, und vor 1 Uhr wurde nichts angezeigt. Sie folgen nun jeder Zählerablesung, in der Übersicht, der Linky-Karte und MQTT.

## 2.0.2

- **Falsche Meldung nach Mitternacht**: Die Meldung „Jour Tempo ROUGE demain“ (oder BLANC) wurde gegen Mitternacht erneut für den falschen Tag gesendet. Der Tempo-Tag wechselt um 6 Uhr, was nun berücksichtigt wird.
- **Kopfzeile von Mitternacht bis 6 Uhr**: „Jusqu'à 6 h“ (bis 6 Uhr) und „Ensuite“ (danach) ersetzen „Aujourd'hui“ und „Demain“, die irreführend waren.

## 2.0.1

- **Import des Enedis-Verlaufs**: Die originale Excel-Datei wird auch dann akzeptiert, wenn Logo und Kopf die Tabelle verschieben. Sie muss nicht mehr von Hand bereinigt werden.

## 2.0.0

**Neue Oberfläche, rote Tage früher angekündigt, Sensoren ohne MQTT.** Enthält die Betas 0.9.12. Einstellungen, Datenbank und Sensoren bleiben unverändert.

- **Neue Oberfläche**, die die alte ersetzt: fünf Menüs statt dreizehn Tabs, auf dem Telefon lesbar; Kopfzeile mit Tempo-Farben, TIC-Status und Auslastung; Übersicht mit Leistungsanzeige, Tempo-Saison und Trends. Die PRM steht im Tab État.
- **Warnpunkte**: rot bei Réseau (EcoWatt, Spitzentag, roter Tag, Enedis-Störung), gelb bei Système (TIC offline, Sicherung fehlgeschlagen).
- **Roter Tag angekündigt**: Sobald RTE einen Spitzentag (PP) meldet, oft zwei Tage vorher, zeigt ihn die Kopfzeile, und bei aktivierten Benachrichtigungen wird eine gesendet.
- **Nächste 14 Tempo-Tage**: veröffentlichte Farbe, angekündigter roter Tag oder nach den Regeln von RTE noch mögliche Farben. 24. und 31. Dezember zählen nicht mehr als mögliche rote Tage.
- **Sensoren ohne MQTT** (Système › Exports): rund sechzig Sensoren direkt in Home Assistant geschrieben oder eine YAML-Konfiguration zum Einfügen. Standardmäßig wird nichts hinzugefügt, der MQTT-Modus bleibt gleich.
- **Behoben: Linky-Karte auf einem alten Tag stehen geblieben.** Ohne roten Tag blieb „gestern“ beim Tag des letzten Neustarts. Fehlende Tage erscheinen von selbst wieder.
- **Farbe des Tages**: wird von RTE gelesen, wenn der Zähler sie nicht liefert.

## 0.9.12-beta3

Beta: vor der stabilen Version auszuprobieren.

- **Linky-Karte auf einem alten Tag stehen geblieben**: Ohne roten Tag blieb „gestern“ beim Tag des letzten Neustarts von Home Assistant. Ein Tag endet nun auch, wenn sich der rote Zählerstand nicht ändert. Fehlende Tage erscheinen von selbst wieder.
- **Nächster angekündigter roter Tag**: kein Fehler mehr im Protokoll von Home Assistant beim Update.

## 0.9.12-beta2

Beta: vor der stabilen Version auszuprobieren. **Rote Tage früher angekündigt, Sensoren ohne MQTT.**

- **Roter Tag angekündigt**: Seit November 2026 ist ein PP-Tag ein roter Tempo-Tag. Sobald RTE ihn meldet, oft zwei Tage vorher, erscheint ein Hinweis in der Kopfzeile und eine Benachrichtigung wird gesendet. Die offizielle Farbe hat Vorrang, sobald sie veröffentlicht ist.
- **Nächste 14 Tage** (Tab Réseau, 7 Tage in der Übersicht): veröffentlichte Farbe, angekündigter roter Tag oder nach Kalender und Quoten von RTE noch mögliche Farben.
- **Sensoren ohne MQTT** (Tab Exports): rund sechzig Sensoren direkt in Home Assistant geschrieben oder eine YAML-Konfiguration zum Einfügen. Der MQTT-Modus bleibt gleich, standardmäßig wird nichts hinzugefügt.
- **Neue Sensoren**: „Jour PP après-demain“ und „Prochain jour rouge annoncé“.
- **Saisonende**: 24. und 31. Dezember zählen nicht mehr zu den möglichen roten Tagen.

## 0.9.12-beta1

Beta: vor der 0.9.12 auszuprobieren. **Neue Oberfläche.**

- **Gruppierte Tabs**: fünf Einträge statt dreizehn (Tableau de bord, Mes données, Contrat, Réseau, Système) mit Aufklappmenüs. Alles passt auf ein Telefon.
- **Kopfzeile**: Tempo-Farbe von heute und morgen, TIC-Status, aktueller Tarif und Auslastung der Vertragsleistung. Ein einziger Knopf für das Design. Die PRM steht im Tab État.
- **Warnpunkte**: rot bei Réseau (EcoWatt, Spitzentag, morgen rot, Enedis-Störung), gelb bei Système (TIC offline, Sicherung fehlgeschlagen).
- **Übersicht**: Begrüßung, Leistungsanzeige, Tempo-Saison, Trends, schraffierte Nebenzeiten und Durchschnittslinie im Diagramm.
- **Beta-Zweig**: Betas werden nicht mehr allen angeboten. Diese Version wird neben der stabilen installiert; `publier_capteur` und `publier_statistiques` sind standardmäßig aus.

## 0.9.11

**Datenbank auf mehrere NAS gesichert, Eco-Devices live gelesen, laufender Tag in der Karte.** Enthält die Betas 1 bis 5.

- **Direkte Sicherung über CIFS/SMB und NFS** (Tab État): die Ordneradresse angeben, `\\192.168.1.22\Partage\linky_tic` oder `192.168.1.22:/volume1/Partage/linky_tic`. Weder in Home Assistant noch auf dem Proxmox-Host muss etwas eingebunden werden.
- **Mehrere Ziele**: bis zu 20 (Synology, OpenMediaVault, Windows, WebDAV, USB-Platte…), jedes mit eigener Häufigkeit und Anzahl an Kopien, gleichzeitig bedient. Fällt eines aus, werden die anderen trotzdem bedient; nach einer Stunde folgt ein neuer Versuch. Eine vorhandene WebDAV-Einstellung wird übernommen.
- **Genaue Meldungen**: falsches Passwort, Freigabe nicht gefunden, fehlende Rechte, Platte voll, Kopie auf der lokalen Platte geblieben…
- **Eco-Devices**: Er kann den ZLinky ersetzen. Aktueller Tarif, Farben von heute und morgen, Tarifoption und Vertragsleistung werden aus seiner Leistungsentität gelesen (Option `entite_sinsts`). Siehe Dokumentation.
- **PRM von Hand eingegeben** (optionale Option `prm`), für Quellen, die sie nicht liefern.
- **Laufender Tag ohne MQTT**: neuer Sensor `sensor.tic_linky_<PRM>_today` (kWh seit Mitternacht, Kosten, HC/HP, Farbe), alle 5 Minuten aktualisiert und von der Karte `content-card-linky-new` 0.19.0 gelesen.
- **Menü für ein Profil ohne Administratorrechte weiterhin unsichtbar** nach dem Update: „In der Seitenleiste anzeigen“ auf der Add-on-Seite aus- und wieder einschalten oder Home Assistant neu starten.

## 0.9.11-beta5

Beta: vor der 0.9.11 auszuprobieren.

- **Laufender Tag ohne MQTT**: neuer Sensor `sensor.tic_linky_<PRM>_today` mit dem Verbrauch seit Mitternacht, den Kosten, der Aufteilung HC/HP und der Farbe, alle 5 Minuten aktualisiert. Die Karte `content-card-linky-new` 0.19.0 findet ihn selbst.

## 0.9.11-beta4

Beta: vor der 0.9.11 auszuprobieren.

- **PRM von Hand eingegeben** (optionale Option `prm`): für Quellen, die die Nummer der Lieferstelle nicht liefern, etwa ein Eco-Devices. Der Sensor der Linky-Karte und der MQTT-Export verwenden dann diese Nummer. Außerhalb von Home Assistant OS steht das Feld im Tab Konfiguration.
- **Eco-Devices**: Der aktuelle Tarif (HP oder HC), die Farben von heute und morgen, die Tarifoption und die Vertragsleistung werden aus der Leistungsentität gelesen („Téléinfo 1“, Option `entite_sinsts`). Die Dokumentation erklärt, wie seine Sensoren anstelle des ZLinky gelesen werden.

## 0.9.11-beta3

Beta: vor der 0.9.11 auszuprobieren.

- **Direkte Verbindung über CIFS/SMB und NFS**: die Ordneradresse eingeben, zum Beispiel `\\192.168.1.22\Freigabe\linky_tic` (wie im Windows-Explorer) mit Benutzer und Passwort, oder `192.168.1.22:/volume1/Freigabe/linky_tic` für NFS. Weder in Home Assistant noch auf dem Proxmox-Host muss etwas eingebunden werden, und fehlende Ordner werden angelegt.
- **Genaue Meldungen**: Server aus, Passwort abgelehnt, Freigabe nicht gefunden, fehlende Rechte oder Platte voll. Eine für eine Freigabe eingegebene `http://`-Adresse wird mit einer Erklärung abgelehnt.

## 0.9.11-beta2

Beta: vor der 0.9.11 auszuprobieren.

- **Kopie auf der lokalen Platte**: Liegt der gewählte Ordner weder auf einer Netzwerkfreigabe noch auf einem anderen Laufwerk, zeigt das Ziel „⚠️ disque local“ (lokale Platte) und erklärt, wie die Freigabe hinzugefügt wird, statt „à jour“ (aktuell). Auch der Test, die gemeinsame Sicherung und das Protokoll weisen darauf hin.

## 0.9.11-beta1

Beta: vor der 0.9.11 auszuprobieren. **Datenbank gleichzeitig auf mehrere NAS, PCs und Anbieter sichern.**

- **Mehrere Ziele** (Tab Status, Karte „Sauvegarder la base“): bis zu 20, jedes mit eigenem Namen, eigener Häufigkeit und Anzahl von Kopien. Die Datenbank wird einmal exportiert und dann gleichzeitig an alle gesendet; fällt eines aus, werden die anderen trotzdem bedient, und es wird eine Stunde später erneut versucht. Schaltfläche **Tout sauvegarder maintenant** (jetzt alles sichern). Ein bestehender WebDAV-Upload wird übernommen.
- **Netzwerkfreigabe oder Laufwerk**: neuer Zieltyp für eine CIFS/SMB- oder NFS-Freigabe (Synology, OpenMediaVault, Windows…) oder ein USB-Laufwerk.
- **Von Home Assistant eingebunden**: Die Freigabe unter *Einstellungen › System › Speicher* mit der Verwendung „Freigabe“ hinzufügen. Sie erscheint unter `/share/<Name>`, und die Oberfläche schlägt bereits eingebundene Freigaben vor. Dafür erhält das Add-on Schreibzugriff auf `/share`.
- **NAS nicht erreichbar**: Es wird nichts ersatzweise auf die Platte von Home Assistant kopiert; der Fehler steht im Protokoll, und eine Stunde später folgt ein neuer Versuch.
- **WebDAV**: Ein Fehler 405 weist jetzt darauf hin, dass Adresse oder Port kein WebDAV-Server ist.

## 0.9.10

**Menü für alle Profile sichtbar, für Nicht-Administratoren schreibgeschützt.**

- **Seitenleiste**: Der Eintrag „Linky TIC“ erschien nur für Administratoren von Home Assistant. Jetzt sehen ihn alle Benutzer. Um ihn für ein Profil auszublenden, die Seitenleiste dieses Profils bearbeiten.
- **Nur Lesen**: Ein Benutzer ohne Administratorrechte sieht Verbrauch, Kosten, Lastkurve, Vertrag, Vergleich und Netz. Die Tabs Exporte und Status sowie alle Eingaben sind ausgeblendet, und das Add-on lehnt seine Änderungen ebenfalls ab. Ein Hinweis „Lecture seule“ (nur Lesen) zeigt es an.
- **Unverändert**: voller Zugriff für Administratoren, über den direkten Port 8100 (ohne Passwort, standardmäßig deaktiviert) und außerhalb von Home Assistant OS.

## 0.9.9

Korrekturen der Oberfläche.

- **„—“ statt „-1,0“**: Bei einer neuen Installation zeigte die Kachel „HC / HP gestern“ im Dashboard „-1,0 / -1,0 kWh“, solange noch kein Tag erfasst war. Sie zeigt jetzt „—“, wie die anderen Kacheln ohne Daten.
- **Configuration beim ersten Öffnen** (außerhalb von Home Assistant OS, zum Beispiel in einem Proxmox-Container): Solange Linky TIC nicht konfiguriert ist, öffnet sich die Oberfläche auf dem Tab Configuration statt auf dem Dashboard.

## 0.9.8

Entspricht 0.9.8-beta1, auf einer echten Installation getestet (Abrechnungszeitraum ab 13.10.).

- **Abrechnungszeitraum ab dem genauen Tag** (Reiter Pro Monat): Ein Zeitraum ab dem 13.10. zählt den 1. bis 12. Oktober nicht mehr mit, die zur vorherigen Rechnung gehören. Der erste Monat zählt nur seine Tage im Zeitraum, und die letzten Tage (1. bis 12.10. des Folgejahres) bilden eine letzte Zeile ohne Abschlag. Verbrauch und Kosten stimmen jetzt mit der Rechnungsaufschlüsselung überein.
- **Geschätzte Nachzahlung nach Jahreszeit**: Jeder kommende Monat wird mit den Kosten desselben Monats im Vorjahr geschätzt, wenn sie vollständig bekannt sind, statt mit dem Durchschnitt der vergangenen Monate (der den Sommer nach einem Start im Winter überschätzte). Ohne Verlauf gelten die durchschnittlichen Tageskosten der bekannten Monate. Die Schätzung jedes kommenden Monats steht in der Tabelle, und die MQTT-Entität „Régularisation estimée“ folgt derselben Berechnung.

## 0.9.8-beta1

Beta: vor der 0.9.8 zum Ausprobieren.

- **Abrechnungszeitraum ab dem genauen Tag** (Reiter Pro Monat): Ein Zeitraum ab dem 13.10. zählt den 1. bis 12. Oktober nicht mehr mit, die zur vorherigen Rechnung gehören. Der erste Monat zählt nur seine Tage im Zeitraum, und die letzten Tage (1. bis 12.10. des Folgejahres) bilden eine letzte Zeile ohne Abschlag. Verbrauch und Kosten stimmen jetzt mit der Rechnungsaufschlüsselung überein.
- **Geschätzte Nachzahlung nach Jahreszeit**: Jeder kommende Monat wird mit den Kosten desselben Monats im Vorjahr geschätzt, wenn sie vollständig bekannt sind, statt mit dem Durchschnitt der vergangenen Monate (der den Sommer nach einem Start im Winter überschätzte). Ohne Verlauf gelten die durchschnittlichen Tageskosten der bekannten Monate. Die Schätzung jedes kommenden Monats steht in der Tabelle, und die MQTT-Entität „Régularisation estimée“ folgt derselben Berechnung.

## 0.9.7

- **Pro Monat**:
  - „Abgebuchte Abschläge“ zählt keine Monate ohne Abbuchung (0 €) mehr;
  - „Tatsächliche Kosten“ heißt jetzt „Kosten des Zeitraums“ und sagt, dass der laufende Monat auf den ganzen Monat hochgerechnet ist;
  - „Geschätzte Nachzahlung“ erscheint nur, wenn im Zeitraum noch Monate folgen (sonst wiederholte sie den Saldo);
  - kein Abschlagsstrich bei 0 € mehr im Diagramm;
  - Status „Normal“ in Grau, damit er nicht mehr mit „Ersparnis“ (grün) verwechselt wird;
  - ein nicht mit dem Abschlag eingegebener Grundpreis wird als „—“ angezeigt (es gilt der des Tarifs).
- Reiterleiste auf mittleren Bildschirmen enger: Sie passt bei etwa 1 000 px Breite in eine Zeile.

## 0.9.6

- **Schnellere Installation und Updates**: Home Assistant lädt das fertige Image von ghcr.io (amd64 und aarch64) herunter, statt es auf Ihrem Gerät zu bauen. Die Versionen der Abhängigkeiten sind festgelegt: Das Image ist das getestete.
- **AppArmor-Profil**: Das Add-on darf nur in seine eigenen Daten (`/data`) und temporären Ordner schreiben und führt nur die Programme seines Images aus. Bessere Sicherheitsbewertung in Home Assistant.
- Die Überwachung des Add-ons läuft über den `HEALTHCHECK` des Images (dieselbe Prüfung `/api/sante` von Oberfläche und Datenbank) statt über die alte Option `watchdog`: Der Supervisor startet das Add-on weiterhin neu, wenn es nicht mehr antwortet.
- Add-on-Optionen in Home Assistant ins Englische übersetzt.

## 0.9.5

- **Korrektur**: Die Optionen `grafana_password`, `admin_password` und `mode_demo` wurden ignoriert, weil `jq`, das sie beim Start liest, im Image fehlte. PostgreSQL-Zugang für Grafana (`grafana_ro`), Vollzugriff (`linky_admin`) und Demo-Modus funktionieren wieder. Das Protokoll zeigt „Accès Grafana activé“, wenn das Passwort übernommen wurde.
- Der Build prüft jetzt, ob `jq` im Image vorhanden ist.

## 0.9.4

- Texte, Dokumentation und mitgelieferter Katalog überarbeitet; Tarifkatalog aktualisiert (Enercoop-Raster „FlexiWatt Nuit & Week-end“ als `HC_NUIT_WEEKEND`). Keine Funktionsänderung.
- Der Sensor der Karte content-card-linky-new wird über die Route `api/capteur` der Oberfläche bereitgestellt.

## 0.9.3

- **Datenbank korrigieren**: Das Einspeisezählwerk **EAIT** (Erzeugung) lässt sich wie die anderen Zählwerke korrigieren (im HACF-Forum gemeldet); die Erzeugung wird sofort neu berechnet. Nützlich, um alte Messwerte in Wh zu entfernen, die vor der automatischen Umrechnung von 0.9.2 gespeichert wurden.
- Die Zählwerke in der Liste sind nach der Zähleroption benannt: „EASF01 Base“, „EASF01 HC“ / „EASF02 HP“ oder die sechs Tempo-Zählwerke.

## 0.9.2

- **Einheiten der Entitäten automatisch umgerechnet** (im HACF-Forum gemeldet): Ein ZLinky, der seine Zählwerke in **Wh** (oder MWh) oder seine Leistung in **kVA** / **kW** veröffentlicht, muss nicht mehr auf kWh und VA umgestellt werden. Die Einheit jeder Entität wird gelesen (Anfangszustand und jeder neue Zustand) und der Wert umgerechnet; der aus Home Assistant gelesene Verlauf übernimmt die aktuelle Einheit der Entität, und ihre Statistiken werden direkt in kWh abgefragt. Vorher wurden Zählwerke in Wh als kWh behandelt (1.000-mal zu große Werte), und ein Einheitenwechsel erzeugte einen riesigen Sprung an einem einzigen Tag.

## 0.9.1

- **Tempo-Farbe der Tage**: Die Uhr des Zählers geht einige Sekunden vor der von Home Assistant; der STGE-Wert des neuen Tempo-Tages mit Zeitstempel 5:59 Uhr wurde dem Vortag zugeordnet und ersetzte dort die Farbe (ein Sonntag z. B. als „Rot“ angezeigt). Behoben:
  - ein zwischen 5:50 und 6:10 Uhr gelesener Wert legt die Farbe nicht mehr fest;
  - jeder Tag erhält die **am häufigsten gelesene** Farbe des Zählers (Farbe des Tages, sonst am Vortag angekündigt, sonst LTARF): ein alter, von Home Assistant erneut veröffentlichter Wert (nachts, bei Rückkehr des ZLinky) setzt sich nicht mehr durch. Diese Abstimmung wird bei jedem Zyklus für die letzten Tage wiederholt.
  - Beim ersten Start werden die vom Zähler gelesenen Farben **einmal über den gesamten Verlauf neu berechnet**, dann die Tage neu berechnet. Manuelle Korrekturen haben weiter Vorrang. Die Kosten waren nicht betroffen (sie stammen aus den Zählwerken).

## 0.9.0

- **Import des Enedis-Verlaufs** (Wunsch aus dem HACF-Forum): Für Nicht-EDF-Kunden werden die auf der Enedis-Website heruntergeladenen Tagesdaten (`.xlsx` direkt gelesen oder als CSV gespeichertes Blatt) über **État › Importer l'historique Enedis** importiert.
  - Werte in kWh oder Wh, Verbrauch oder kumulierte Zählerstände, Excel-Datumswerte: alles wird erkannt; eine als „index“ angekündigte Datei mit Tagesverbräuchen wird als solche gelesen.
  - Der Verbrauch wird bei Option Base übernommen, die eingespeiste Erzeugung bei allen Optionen. Der Zählerstand wird rückwärts ab dem ersten ZLinky-Messwert (oder EDF-Import) rekonstruiert, der nie ersetzt wird.
- **Solarerzeugung und EDF-OA-Vergütung** (Wunsch aus dem HACF-Forum): neuer Reiter **☀️ Production**, angezeigt, sobald der Zähler das Einspeisezählwerk (EAIT) veröffentlicht.
  - Erzeugung pro Tag, Monat und Vertragsjahr, Diagramm der letzten 30 Tage.
  - **Abnahmevertrag**: Inbetriebnahmedatum und datierte Tarife (jährlich angepasst); Einnahmen jedes Tages zum geltenden Tarif.
  - MQTT-Export und Discovery: Erzeugung heute, gestern, im Monat und im Vertragsjahr, Einnahmen des Monats und des Jahres, **Vergütungstarif** (Rückspeisepreis für das Energie-Dashboard).
  - Berechnung aus den stündlichen Maxima des Zählwerks durch PostgreSQL: schnell, auch bei Tausenden Messwerten pro Tag.
- Lokale Demo: `LINKY_TIC_DEMO_SOLAIRE=1` fügt fiktive Solarmodule und einen Abnahmevertrag hinzu.

## 0.8.2

- **Dashboard**: zwei Kacheln für den laufenden Tag, **Aujourd'hui** (kWh seit Mitternacht, Kosten, Berechnungszeit) und **HC / HP aujourd'hui** (Farbe des Tages und aktueller Tarif; bei Option Base ausgeblendet).
- **Live**: Beim Öffnen des Dashboards wird der laufende Tag neu berechnet (höchstens einmal pro Minute, zusätzlich zum 5-Minuten-Zyklus), und Kacheln und Diagramm werden jede Minute aktualisiert, solange es angezeigt wird.
- Kompaktere Kacheln: alle neun passen auf einem breiten Bildschirm in eine Zeile, der Wert bricht nicht mehr um.

## 0.8.1

- **Höchstleistung**: Der Balken einer vor 6 Uhr gemessenen Spitze erhält die Tempo-Farbe des Vortags (der Tempo-Tag geht von 6 bis 6 Uhr), nicht mehr die des um 6 Uhr beginnenden Tages (im HACF-Forum gemeldet). Der Tooltip zeigt die Farbe des Tages zum Zeitpunkt der Spitze.

## 0.8.0

- **Optionen Base und Nebenzeiten (HC/HP)**: Linky TIC ist nicht mehr auf Zähler mit Tempo-Option beschränkt (Wunsch aus dem HACF-Forum).
  - Die Option wird **am Zähler gelesen** (NGTF: `BASE`, `H PLEINE/CREUSE`, `TEMPO`) oder über die neue Option `option_tarifaire` erzwungen (auch im Reiter Configuration außerhalb von Home Assistant OS). Ein Optionswechsel startet die Berechnung des Verlaufs neu.
  - Gelesene Zählwerke je Option: EASF01 bei Base; EASF01 (HC) und EASF02 (HP) bei Nebenzeiten; alle sechs bei Tempo.
  - Außerhalb von Tempo keine Tagesfarbe: die Bildschirme zeigen **Base** oder **HC** und **HP**, ohne Spalten oder Legenden Blau / Weiß / Rot; die Farbpunkte in der Kopfzeile sind ausgeblendet.
  - **Vertrag**: Die Katalogtarife **Base** oder **HC/HP** gelten je nach Option (inkl. Rasterhistorie); die manuelle Eingabe verlangt einen Preis (Base) oder zwei (HC und HP).
  - **Vergleich**: Das von Hand eingegebene Raster wird in der Option des Zählers bewertet.
  - **Energie-Statistiken**: `linky_tic:conso_base` / `cout_base` oder `conso_hc`, `conso_hp`… außerhalb von Tempo.
  - **MQTT-Export und Discovery**: Entitäten **Index Base**, **Index HC** / **Index HP**, **Prix Base** oder **Prix HC** / **Prix HP**; Weiß- und Rotpreise sowie die Farbe von gestern werden außerhalb von Tempo nicht mehr veröffentlicht.
  - Import der EDF-Dateien außerhalb von Tempo: die Kurve wird übernommen (Nebenzeiten 22 bis 6 Uhr).
- Lokale Demo: `LINKY_TIC_DEMO_OPTION=BASE` oder `HC` für einen fiktiven Zähler mit anderer Option.
- Oberfläche: Ein per Direktlink geöffneter Reiter wartet auf den Zustand von Linky TIC (Zähleroption), bevor er angezeigt wird.

## 0.7.1

- **Tempo-Preise im MQTT-Export** (Wunsch aus dem HACF-Forum): neues Topic `prix` mit dem geltenden Raster, `BLEU`, `BLANC` und `ROUGE` × `HC` und `HP` in €/kWh brutto, sowie dem monatlichen Grundpreis. Diese Werte folgen dem unter **Contrat** gewählten Tarif, den der Tarifkatalog aktuell hält (oder deinen eingegebenen Preisen).
  - Home-Assistant-Discovery: 6 Entitäten **Prix bleu HC** … **Prix rouge HP** (EUR/kWh) und **Abonnement mensuel**; die erste trägt das ganze Raster als Attribute.
  - MQTT-Nachrichtenbetrachter: Kategorie „Prix“.

## 0.7.0

- **Reiter Configuration außerhalb von Home Assistant OS** (LXC-Container [linky-tic-proxmox](https://github.com/Marlboro62/linky-tic-proxmox)…): ZLinky-Quelle (Zigbee2MQTT: Broker, Port, Topic, Zugangsdaten, TLS; oder Home-Assistant-Entitäten) und Home Assistant (Adresse und langlebiges Token, optional mit Zigbee2MQTT) werden in der Oberfläche eingestellt.
  - Beim ersten Öffnen öffnet sich der Reiter automatisch: solange nichts eingestellt ist, wartet Linky TIC, ohne sich zu verbinden.
  - Schaltflächen **Tester le broker** (wartet auf eine ZLinky-Nachricht im Topic) und **Tester Home Assistant**.
  - **Enregistrer et redémarrer** schreibt die Einstellungen in die Optionsdatei und startet Linky TIC neu (systemd); Geheimnisse werden nie an die Oberfläche zurückgegeben.
- Außerhalb von Home Assistant OS ist das Kästchen „Broker de Home Assistant“ des MQTT-Exports deaktiviert (kein Supervisor).
- Im Add-on ändert sich nichts: die Einstellungen bleiben im Konfigurationsreiter von Home Assistant, und der Reiter der Oberfläche erscheint nicht.

## 0.6.0

- **Quelle Zigbee2MQTT** (Option `source: mqtt`): Der ZLinky wird **direkt aus dem Zigbee2MQTT-Topic** gelesen (standardmäßig `zigbee2mqtt/Lixee`, Broker und Zugangsdaten in den Optionen), ohne Umweg über Home Assistant. Nützlich, wenn Zigbee2MQTT auf einem anderen Server läuft, und für die Installation im LXC-Container ([linky-tic-proxmox](https://github.com/Marlboro62/linky-tic-proxmox)).
  - Übernommene Schlüssel des LiXee-Konverters: Zählwerke `current_tier1…6_summ_delivered` (EASF01 bis 06), `current_summ_delivered` (EAST), `current_price` (LTARF), `current_tarif` (NGTF), `status_register` (STGE), `apparent_power` (SINSTS), `active_power` (CCASN), `active_power_max` und `drawn_v_a_max_n1` (SMAXSN), `available_power` (PREF), `site_id` (PRM).
  - Nur geänderte Werte werden gespeichert (Zigbee2MQTT veröffentlicht die ganze Nachricht erneut).
  - Home Assistant wird **optional**: ohne Token kommen die Entitäten über den MQTT-Export mit Discovery; mit Home Assistant bleiben Sensor, Energie-Statistiken und Benachrichtigungen verfügbar.
  - Reiter Status: verwendete Quelle und Brokerzustand. Automatische Wiederverbindung zum Broker.
- Die Standardquelle bleibt `ha`: für eine bestehende Installation ändert sich nichts.

## 0.5.1

- **Demo-Modus**: Die TIC wird nach 15 Minuten nicht mehr als „offline“ angezeigt. Der fiktive ZLinky sendet nicht fortlaufend; er gilt jetzt immer als online (Reiter Status, MQTT-Entität „TIC en ligne“, Warnung „ZLinky muet“).
- **Online-Demo** auf GitHub Pages: https://marlboro62.github.io/linky-tic-addon/demo/ (eingefrorener Schnappschuss, Aktionen deaktiviert).

## 0.5.0

Erste stabile und öffentliche Version. Sie umfasst die gesamte Arbeit der Betas 0.4.0-beta1 bis beta33 (Details unten):
- Tagesverbrauch, Neben-/Hauptzeit je Tempo-Farbe, Kosten mit datierten Rastern, Höchstleistung und 30-Min-Kurve, **allein aus der TIC** des ZLinky, mit dem Verlauf vor dem ZLinky (EDF-Archiv);
- Abschläge, Saldo und geschätzte Nachzahlung, Rechnungsaufschlüsselung, **Vergleich aller Tarife** des gemeinsamen Katalogs;
- **Reiter Netz**: Tempo und Saisonende, EJP, PP-Tage, EcoWatt, CO₂-Intensität, Enedis-Dienste, ohne Konto;
- Home-Assistant-**Benachrichtigungen**, **Analyse der Vertragsleistung**, **MQTT-Export** mit Home-Assistant-Discovery (rund sechzig Entitäten, darunter der aktuelle kWh-Preis), InfluxDB und VictoriaMetrics, **Grafana**-Dashboard;
- Home-Assistant-Sicherung **im laufenden Betrieb**, Watchdog, Export und Wiederherstellung der Datenbank, WebDAV-Upload, **Demo-Modus**.

Weitere Änderungen dieser Version:
- **Demo-Modus**: Die Tempo-Karte des Reiters Netz wird aus dem fiktiven Kalender berechnet.
- **Behoben**: Das direkte Öffnen oder Neuladen der Seite auf dem Reiter Vergleich zeigte „Cannot access 'CP' before initialization“; der Anfangsreiter wird jetzt geöffnet, wenn das ganze Skript geladen ist.
- **Behoben**: Beim Öffnen auf einem Reiter (Link `#etat`…) scrollte der Browser zum gleichnamigen Abschnitt. Reiter-Links haben jetzt die Form `#/etat`; alte werden weiter erkannt.
- Öffentliches Repository: Installation ohne Token, Schaltfläche „Repository hinzufügen“, Demo-Bildschirmfotos im README, MIT-Lizenz.

## 0.4.0-beta33

- **Ende der Tempo-Saison** (Reiter Netz, Tempo-Karte): verbleibende rote Tage im Verhältnis zu den Werktagen, auf die sie noch fallen können (Montag bis Freitag, ohne Feiertage, bis 31. März), also der Anteil der kommenden Werktage, die rot sein werden, und die durchschnittliche Zahl pro Woche; gleiche Berechnung für weiße Tage (ohne Sonntage, bis 31. August). MQTT-Entität „Jours ouvrés à venir en rouge“ (%).
- **Datenbankgröße** (Reiter Status): Gesamtgröße, größte Tabellen und in 30 Tagen hinzugefügte Messwerte. Rohmesswerte werden nicht reduziert: sie dienen der Neuberechnung des gesamten Verlaufs, wenn sich ein Preisraster ändert, und belegen nur einige Dutzend MB.

## 0.4.0-beta32

- **Aktueller kWh-Preis** (MQTT, €/kWh brutto): Preis der aktuellen Farbe und Stunde nach deinem Raster. Im Energie-Dashboard als „Entität mit aktuellem Preis“ wählbar, um auch den Verbrauch jedes erfassten Geräts zu bewerten.
- **MQTT-Discovery nur bei Änderung erneut gesendet** (oder bei Brokerwechsel), mindestens einmal pro Stunde; mit „Publier maintenant“ immer gesendet. Weniger Verkehr, besonders über eine Mosquitto-Bridge.
- **Gemeinsame Berechnung**: MQTT-Export und Benachrichtigungen nutzen denselben Inhalt, einmal pro 5-Minuten-Zyklus berechnet.
- **Abschlagswarnung**: erst ab 7 Datentagen im Monat (am Monatsanfang blähte ein einziger roter Tag die Schätzung auf).

## 0.4.0-beta31

- **Reiter Netz neu geordnet**: Übersichtsbanner „Heute / Morgen“ oben (Tempo, EJP, PP-Tag, EcoWatt, CO₂); geordnetes Raster: Tempo, EJP und EcoWatt, dann PP-Tage in doppelter Breite (Regeln rechts) neben der CO₂-Intensität, dann der Status der Enedis-Dienste über die volle Breite. Keine großen Lücken mehr zwischen den Karten; 2 Spalten, dann 1 auf schmaleren Bildschirmen.
- **EcoWatt**: Tage in chronologischer Reihenfolge, ab heute.

## 0.4.0-beta30

- **EJP-Tage** (MQTT): „Oui“ / „Non“ statt „Activé“ / „Désactivé“ (Sensoren statt binärer Sensoren; die alten werden automatisch aus Home Assistant entfernt). Unbekannter Wert, solange der EDF-Kalender nicht gelesen ist.
- **Abschlagsstatus** (MQTT): „Économie“, „Normal“ oder „Dépassement“ statt des Rohwerts.

## 0.4.0-beta29

- **Home-Assistant-Benachrichtigungen** (Reiter Status): morgen roter (oder weißer) Tempo-Tag, morgen PP- oder EJP-Tag, EcoWatt orange oder rot, Abschlag überschritten, Leistung nahe am Limit (Tagesmaximum, einstellbare Schwelle), stummer ZLinky. Jede Warnung wird nur einmal gesendet; Dienst nach Wahl: dauerhafte Benachrichtigung oder `notify.*` (Mobil-App). Schaltfläche „Envoyer un test“.
- **Vertragsleistung** (Reiter Leistung): Jahresmaximum, 95. Perzentil, Tage über 90 % und 100 %, Empfehlung (beibehalten, senken, eine Stufe erhöhen) und jährliche Grundpreisdifferenz laut Katalog deines Tarifs.
- **MQTT**: Auslastung, Abschlagssaldo und geschätzte Nachzahlung (nach dem Periodenbeginn des Reiters Verbrauch, jetzt auch vom Add-on gespeichert), Empfehlung und Tage nahe der Vertragsleistung, Jahreshöchstleistung. Bei Tempo heißen die Zählwerke „Index HC Bleu“… und sind aktiviert; Einspeisezählwerk (EAIT) wird veröffentlicht, falls vorhanden.
- **Vergleich**: Nebenzeiten des Verteilnetzbetreibers **am Zähler gelesen** (Verteilnetz-Zählwerk im STGE, letzte 30 Tage), standardmäßig verwendet und neben der Eingabe angeboten.
- **Grafana**: fertiges Dashboard zum Importieren (`grafana/linky-tic.json`), Abfragen in den Tests gegen das echte Schema geprüft.
- **Reiter Status**: Auslastung, Einspeisezählwerk (EAIT), falls vorhanden, und erklärte „pointe mobile“-Bits des STGE: bei Tempo meldet der Zähler dort die Farbe des Tages (PM0 blau, PM1 weiß, PM2 rot) und als Vorankündigung die von morgen.

## 0.4.0-beta28

- **Home-Assistant-Sicherung im laufenden Betrieb**: Das Add-on stoppt während der Sicherungen nicht mehr. Unmittelbar davor wird die Datenbank per `pg_dump` nach `/data/sauvegarde_ha` kopiert (konsistente Kopie), und die PostgreSQL-Dateien werden von der Sicherung ausgeschlossen. Nach einer Wiederherstellung wird die Datenbank beim Start aus dieser Kopie neu erstellt. Eine auf einem laufenden System zurückgebliebene Kopie wird einfach gelöscht, ohne die Datenbank zu berühren.
- **Watchdog**: Route `/api/sante` (Oberfläche und Datenbank); der Supervisor startet das Add-on neu, wenn es nicht mehr antwortet.
- **TIC online**: Das Add-on verfolgt den zuletzt vom ZLinky empfangenen Wert. Offline, wenn seit 15 Minuten nichts kam oder der ZLinky in Home Assistant nicht verfügbar ist: Reiter Status sowie MQTT-Entitäten „TIC en ligne“ und „Dernière valeur du ZLinky“ (Diagnose).
- **CI**: Syntax der Oberfläche (JavaScript) und der Shell-Skripte geprüft, und vollständiger Test der Sicherung im laufenden Betrieb im Image (Kopie, Wiederherstellung, vergessene Kopie).

## 0.4.0-beta27

- **EcoWatt ohne Konto: Prognose T bis T+3**, gelesen wie auf RTEs Website monecowatt.fr (öffentliche Signaldatei), statt nur der vergangenen Tage von ODRÉ, die am Vortag enden.
  - Gleiche Auswertung wie die Website: Tagesstufe und stündliche Zeitfenster; eine alte Datei wird verschoben, und Tage ohne veröffentlichtes Signal gelten als „keine Warnung“ (im Reiter Netz als „par défaut“ angezeigt).
  - Vergangene Tage bleiben die von ODRÉ; ohne monecowatt.fr zurück zu ODRÉ allein. Der RTE-API-Schlüssel hat Vorrang, wenn er eingegeben ist.
  - Entitäten „EcoWatt aujourd'hui“ und „EcoWatt demain“: CO₂-arme Erzeugung, keine Warnung, angespanntes oder sehr angespanntes Stromsystem.

## 0.4.0-beta26

- **Home-Assistant-MQTT-Discovery** (MQTT-Karte, standardmäßig aktiviert): Home Assistant legt aus den Exportnachrichten das Gerät „Linky TIC“ mit rund fünfzig Entitäten an: Leistung, Tempo-Farben, Zählwerke, Verbrauch und Kosten (Tag, Vortag, Woche, Monat, Jahr), geschätzte Monatsrechnung und Differenz zum Abschlag, verbleibende Tempo-, EJP- und PP-Tage, EcoWatt, CO₂-Intensität, Enedis-APIs, Rang des Tarifs und mögliche Ersparnis, Version und letzte Veröffentlichung.
  - Konfigurationen unter `homeassistant/<komponente>/linky_tic_<PRM>/<entität>/config` (einstellbares Präfix), immer gespeichert; das Deaktivieren des Kästchens löscht sie.
  - Verfügbarkeit über das Topic `etat`. Die Zählwerke EASF01 bis EASF06 sind standardmäßig deaktiviert.
  - Neue Felder in den Nachrichten: `aujourdhui` und `demain` für PP-Tage und EcoWatt, `economie` im Vergleich.
  - Bei einem externen Broker zeigt die Karte die Zeilen für die `bridge.conf` einer Mosquitto-Bridge.

## 0.4.0-beta25

- **Energie-Statistiken**: Für Kostenstatistiken (€) wird das Metadatum `unit_class` jetzt ausdrücklich mit dem Wert `null` gesendet. Es fehlte, was in Home Assistant bei jedem Import die Warnung „recorder/import_statistics called without specifying unit_class in metadata“ auslöste (über 1.200-mal); ab HA 2026.11 wären diese Importe abgelehnt worden.

## 0.4.0-beta24

- **MQTT-Export** (Reiter Exports): alle Daten werden als JSON veröffentlicht, als gespeicherte Nachrichten, unter `linky_tic/<PRM>/`.
  - **Inhalt**: Status, Momentanwerte, Verbrauch (heute, gestern, Woche, Monat, Jahr, letzte 7 Tage), Monatsbilanz, Netzsignale (Tempo, EJP, PP-Tage, EcoWatt, CO₂, Enedis) und Tarifvergleich.
  - **Broker**: standardmäßig der von Home Assistant (Mosquitto), mit vom Supervisor gelieferten Zugangsdaten (`services: mqtt:want`), oder jeder beliebige Broker (Host, Port, Zugangsdaten, TLS).
  - **Einstellungen**: Präfix, QoS, retain und Intervall.
  - **Schaltflächen** Verbindung testen und Jetzt veröffentlichen. Die Karte **Messages MQTT** liest den Broker zurück und zeigt die Nachrichten nach Kategorie.
  - Die letzte Nachricht geht mit QoS 1 und Bestätigung raus: keine QoS-0-Nachricht geht beim Trennen verloren.
- Kontrollkästchen der Formulare an ihrem Text ausgerichtet (MQTT, WebDAV).
- Die PC-Demo läuft unter Windows mit MQTT-Export („selector“-Schleife); die Befehle `pg_dump` und `psql` laufen in einem eigenen Thread.

## 0.4.0-beta23

- **PP-Tage (Spitzenzeiten)** im Reiter Netz: PP-Signale des Kapazitätsmechanismus, gelesen über die öffentliche RTE-API (services-rte.fr, ohne Konto).
  - **Heute, morgen und übermorgen**: PP-Tag, nicht PP, Veröffentlichung ausstehend oder außerhalb des Zeitraums.
  - **Banner „nächste Ankündigung“**: ein PP-Tag wird T-2 mittags oder T-1 um 9:30 Uhr angekündigt, ein Nicht-PP-Tag am Vortag um 19 Uhr.
  - **Zähler**: gemeldete Tage von 22 und verbleibende, davon 6 vor dem 31. Dezember.
  - **Saisondaten** (1. November → 31. März) und Datum der letzten RTE-Veröffentlichung.
  - **Regeln im Klartext**: nur Werktage; nie Wochenenden, Feiertage, 24. und 31. Dezember; Ankündigung ab T-3, wenn EcoWatt orange oder rot ist; ein PP-Tag wird nie annulliert.

## 0.4.0-beta22

- **Reiter Netz**: fünf Karten, direkt aus öffentlichen Quellen gelesen, ohne Konto und ohne Home-Assistant-Integration.
  - **Tempo** (RTE): heute, morgen, verbrauchte und verbleibende Tage der Saison.
  - **EJP** (EDF): heute, morgen, ausgelöste und verbleibende Tage, letzte EJP-Tage.
  - **EcoWatt** (RTE): stündliches Signal. Vergangene Tage kommen aus den Open Data; die Prognose der nächsten 4 Tage erfordert einen optionalen RTE-Schlüssel (Option `rte_ecowatt_cle`).
  - **CO₂-Intensität** (RTE éCO2mix): gCO₂eq/kWh, fossiler Anteil, 24-h-Minimum und -Maximum, Stundenkurve, CO₂ des Haushalts am Tag.
  - **Status der Enedis-Dienste** (DataHub): die Data-Connect-Produktions-APIs.
- **Vergleich**: EJP-Tarife werden anhand der **echten EJP-Tage** des EDF-Kalenders bewertet und nicht mehr mit ≈ markiert.
- Optionen `signaux` und `rte_ecowatt_cle`.

## 0.4.0-beta21

- **Breitere Oberfläche**: die Seite nutzt bis zu 1.920 px Breite (statt 1.280 px), wie die Navigationsleiste. Die Vergleichstabelle passt vollständig auf einen breiten Bildschirm, und lange Tarifnamen brechen um.
- **Vergleich**: In der Kachel „La moins chère“ steht die Differenz in einer eigenen Zeile („… über den Zeitraum, also … pro Monat“). Das doppelte „· ·“ ist verschwunden.

## 0.4.0-beta20

- **Verbrauch je Jahr und je Vertragszeitraum, zusammen**: die Karten je Kalenderjahr (1. Januar → 31. Dezember) bleiben, und eine zweite Kartenreihe folgt dem **Vertragsdatum** („Début du contrat“, z. B. 13.10.). Jeder Zeitraum beginnt an diesem Datum neu, wie Rechnungen und Abschlagsplan. Beide Reihen werden mit demselben Vorjahreszeitraum verglichen, in kWh oder €. Die Analysen der Seite (Aufteilung, Monatsvergleiche) und die Monatsseite folgen dem Vertragszeitraum.

## 0.4.0-beta19

- **Tarifvergleich** (neuer Reiter): dein tatsächlicher Verbrauch im Zeitraum (standardmäßig letzte 12 Monate), Halbstunde für Halbstunde, zum aktuellen Preis jedes Katalogtarifs für deine Leistung bewertet, Grundpreis inklusive.
  - **Rangliste** vom günstigsten zum teuersten. **Dein Tarif** (Katalog oder eingegebenes Raster) ist an seinem Rang hervorgehoben.
  - **Differenz** zu deinem Tarif über den Zeitraum und **pro Abschlag**. Das Dashboard nennt auch den geschätzten Abschlag mit dem günstigsten Tarif.
  - **Alle Tariftypen** werden bewertet: Base, HC/HP, Tempo, EJP, Base Week-end, HC Week-end, HC Nuit & Week-end, saisonal, Flex.
  - **Filter nach Tariftyp**.
  - Einstellbare **Nebenzeiten** der HC/HP-Tarife (Zeitfenster deines Anschlusspunkts).
  - **Näherungen** mit ≈ markiert: EJP-, Flex- und Spitzentage den roten Tempo-Tagen gleichgesetzt.

## 0.4.0-beta18

- **Demo-Modus**: ein Jahr fiktiver, glaubwürdiger Daten (Tempo-Kalender jeder Saison, elektrisch beheizter Haushalt mit 9 kVA, EDF-Tempo-Tarif, Abschläge), durch dieselbe Engine wie der EDF-Import verarbeitet.
  - Im Add-on: Option `mode_demo` mit separater Datenbank `linky_tic_demo`. In Home Assistant wird nichts gelesen oder geschrieben, und ein Banner „Mode démo“ wird angezeigt.
  - Auf einem PC: `python -m linky_tic.demo` mit portablem PostgreSQL in einem temporären Ordner, unter http://localhost:8099.
- **Datenbank korrigieren** (Reiter Status):
  - die Tempo-Farbe eines Tages erzwingen, mit Vorrang vor dem Zähler und umkehrbar;
  - die Messwerte eines Zeitraums anzeigen und löschen;
  - einen Zeitraum neu berechnen.
  Jede Korrektur wird protokolliert und von einer Neuberechnung gefolgt.
- **Vollzugriff** auf die Datenbank: Option `admin_password` (Benutzer `linky_admin`, Lesen und Schreiben, Port 5432) für pgAdmin oder DBeaver.
- **Datenbank sichern** (Reiter Status):
  - Herunterladen eines Exports `linky_tic_….sql.gz` (`pg_dump`);
  - Wiederherstellung aus dieser Datei, ganz oder gar nicht, nach einer Kopie der aktuellen Datenbank;
  - automatischer Upload per **WebDAV** (Synology, Nextcloud, ownCloud…), mit einstellbarer Häufigkeit und Rotation der Kopien.

## 0.4.0-beta17

- **Vollständiges README**: Vorstellung und Vorteile, Voraussetzungen (Zigbee2MQTT oder ZHA), Installation, Optionen, erste Schritte, Preise und Rechnungen, Tempo-Farben, EDF-Verlauf, Exporte InfluxDB, VictoriaMetrics, Grafana und JC144, Sicherungen, Einschränkungen, Entwicklung.
- **Add-on-Dokumentation** (Reiter Dokumentation) aktualisiert: Farbe von morgen über RTE, Design, Eingabe der Nettopreise einer Rechnung, Rechnungsaufschlüsselung, Optionen `url_catalogue`, `rte_tempo`, `grafana_password` und `debug`.
- Beschreibung des Add-ons neu geschrieben.

## 0.4.0-beta16

- **Farbe von morgen direkt bei RTE gelesen**, ohne Abhängigkeit von einer anderen Integration: das Add-on fragt die öffentlichen Open Data von RTE ab (`tempoLight`, Quelle der Seite „Calendrier Tempo“ auf services-rte.com, ohne Konto oder Schlüssel), alle 15 Min. von 10 Uhr bis Mitternacht, solange die Farbe nicht veröffentlicht ist, sonst stündlich. Option „Von RTE veröffentlichte Farbe von morgen“ (standardmäßig aktiviert).
- Die Option „Von RTE angekündigte Farbe von morgen“ aus beta15 (Entität einer anderen Integration) entfällt.
- **Keine Abhängigkeit mehr von einer anderen Integration**: die Option „Präfix der Tempo-Preisentitäten“, die das Raster beim ersten Start mit externen Preisentitäten vorbefüllte, entfällt. Beim ersten Start lädt das Protokoll ein, den Tarif unter Contrat → Mon offre zu wählen.
- Zwischen Mitternacht und 6 Uhr bezeichnet „morgen“ korrekt den um 6 Uhr beginnenden Tempo-Tag.
- **Neues Design „glänzend grün“**, dunkel und hell, statt des alten blauen: Glaskarten mit grünem Schimmer, glänzende grüne Schaltflächen, Nebenzeiten grün und Hauptzeiten bernsteinfarben. Auswahl oben rechts: **Auto** (folgt dem dunklen oder hellen Modus von Home Assistant), **Sombre** oder **Clair**, im Browser gespeichert.

## 0.4.0-beta15

- **Farbe von morgen ab der Ankündigung durch RTE**: der Zähler erhält die Farbe des Folgetags von Enedis erst um 20 Uhr (manchmal gar nicht). Die neue Option „Von RTE angekündigte Farbe von morgen“ (eine Entität mit der Tempo-Farbe von morgen) liefert sie ab etwa 10:40 Uhr, angezeigt als „Blanc (annonce RTE)“. Die Farbe des Zählers hat Vorrang, sobald sie eintrifft. Die Ankündigung wird nur verwendet, wenn die Entität am selben Tag aktualisiert wurde, und von 6 Uhr bis Mitternacht.

## 0.4.0-beta14

- **Eingabe der Preise einer Rechnung** (Reiter Vertrag, „Saisie manuelle d'une grille“):
  - jedes datierte Raster kann die sechs kWh-Preise, den **monatlichen Grundpreis** oder beides enthalten (z. B. nur eine Grundpreisänderung);
  - **Nettopreise wie auf der Rechnung**: das Add-on schlägt die zum Startdatum geltende Stromsteuer und MwSt. sowie die monatliche CTA auf den Grundpreis auf. Es zeigt die verwendeten Bruttopreise;
  - die Rasterliste zeigt den Grundpreis jedes Rasters; „Reprendre“ übernimmt es, „Supprimer“ entfernt das Raster und seinen Grundpreis.
- **Grundpreis tagesanteilig**, wenn er sich im Monat ändert (Monatlich, Abrechnungsdetail).
- **Historische Steuersätze** vorbefüllt: Stromsteuer von 0,1 c€/kWh (2022) bis 3,085 c€/kWh (Februar 2026) und 5,5 % MwSt. auf den Grundpreis bis 31. Juli 2025. Aus Nettopreisen berechnete Kosten und die Steueraufschlüsselung stimmen über den gesamten Verlauf.

## 0.4.0-beta13

- **Symbol und Logo** des Add-ons (`icon.png`, `logo.png`), im Store und auf der Add-on-Seite unter HAOS angezeigt.

## 0.4.0-beta12

- **Import des EDF-Verlaufs** (Reiter Status): das Archiv „Télécharger mes données“ aus dem EDF-Kundenbereich (`mes-donnees-elec-….zip`) unverändert oder seine CSV-Dateien ablegen. Es enthält bis zu 3 Jahre Verlauf aus der Zeit vor dem ZLinky.
  - **Kurve**: die Enedis-Halbstundenkurve rekonstruiert die Tempo-Zählwerke Halbstunde für Halbstunde. Die Farbe jedes Tages stammt aus den EDF-Zählerständen, die Nebenzeiten sind die von Tempo (22 – 6 Uhr).
  - **Vor der Kurve** (EDF liefert nur 2 Jahre) ein Messwert pro Tag aus den EDF-Zählerständen, auf die kWh genau.
  - **Tage ohne Kurve**: mit den EDF-Zählerständen ergänzt.
  - **Lückenloser Anschluss** an den ersten ZLinky-Messwert, dessen Daten nie ersetzt werden. Ein neuer Import ersetzt den vorherigen.
  - **Nach dem Import** wird alles neu berechnet (Tage, Kosten, 30-Min-Kurve, EDF-Höchstleistung), und Energie-Statistiken und Exporte starten von vorn.
  - **Bericht** und Kontrolle mit `ma-conso-quotidienne` (auf die kWh gerundet). Bei einem echten 3-Jahres-Archiv: mittlere Abweichung 0,33 kWh pro Tag, und die Summe 2025 ist identisch mit der von EDF.

## 0.4.0-beta11

- **Geschätzte Rechnungsaufschlüsselung** (Monatsseite), wie auf der Rechnung: Energie netto (Lieferung und Netz), Stromsteuer, Grundpreis netto (inkl. CTA) und MwSt., mit ihrem Anteil und der Bruttosumme. Die Beträge gelten für den gewählten Abrechnungszeitraum, von seinem ersten Tag bis gestern. Da die Preise brutto sind, sind diese Steuern bereits in der Summe enthalten.
- **Datierte Steuersätze** (Tabelle `taux_taxes`, Migration 005): Stromsteuer in c€/kWh netto, MwSt. auf Verbrauch und Grundpreis, auf der Monatsseite einstellbar. Standardmäßig die Werte der EDF-Raster vom 15. September 2026: Stromsteuer 3,062 c€/kWh netto, MwSt. 20 %.

## 0.4.0-beta10

- **Export für den Tarifvergleicher von JC144** ([EDF_Simulateur_Prix](https://github.com/JC144/EDF_Simulateur_Prix)): Reiter 30-Min-Kurve, Schaltfläche „Télécharger le CSV“, für einen frei wählbaren Zeitraum. Die Datei `conso-courbe-30min_<PRM>_<start>-<ende>.csv` übernimmt genau das Format seines Enedis-Exportskripts: Ortszeit am Ende der Halbstunde, mittlere Leistung in W. Der Simulator erkennt sie an ihrem Namen, ohne Einstellung.
  - **Nur vollständige Tage**, immer 48 Zeilen, da der Simulator die Schrittweite aus der Punktzahl des Tages ableitet. Bei Zeitumstellungen sind nicht existierende Halbstunden 0 W, doppelt existierende werden zusammengelegt: die Energie des Tages bleibt erhalten.

## 0.4.0-beta9

Korrektur des Katalogs:
- **Katalog**: die beiden Enercoop-Raster „FlexiWatt Nuit & Week-end“ (26.02.2026 und 01.08.2026) wechseln vom Typ `HC_HP` zu `HC_NUIT_WEEKEND`, mit Wochenendpreisen gleich dem HC-Preis. Vorher wurde das Wochenende als Hauptzeit gezählt, obwohl dieser Tarif es vollständig als Nebenzeit abrechnet.
- **Prüfung**: eine Warnung meldet einen Typ, der nicht zum Tarifnamen passt: ein Name, der Wochenende nahelegt, ohne Wochenendtyp, oder eine Flex-Option als SEASONAL eingeordnet. Im KI-Modus ist ein solcher Tarif standardmäßig abgewählt.

## 0.4.0-beta8

- **Reiter Exports**: Senden an **InfluxDB** (1.8: Datenbank und Benutzer; 2.x: Organisation, Bucket und Token) und an **VictoriaMetrics** (Label `db`, optionale Basic Auth), im Format „line protocol“.
  - **Daten nach Wahl**: Tage (kWh je Farbe und Tarif, Kosten, Höchstleistung), Stunden (je Farbe und Tarif) und 30-Min-Kurve. Messungen: `linky_tic_jour`, `linky_tic_heure`, `linky_tic_courbe`.
  - **Automatischer Versand** im gewählten Intervall (mindestens 15 Min.): beim ersten Mal der gesamte Verlauf, dann bei jedem Durchlauf die letzten 3 Tage.
  - **Schaltflächen**: Verbindung testen, jetzt exportieren, alles erneut senden, vorhandene Metriken anzeigen.
  - **Geheimnisse**: Passwörter und Token werden nie an die Oberfläche zurückgegeben.
- **Schreibgeschützter Grafana-Zugang** zu PostgreSQL: Option `grafana_password` (Benutzer `grafana_ro`, Datenbank `linky_tic`, Port 5432 unter Netzwerk einzutragen). Die interne Tabelle `etat`, die die Geheimnisse der Exporte enthält, bleibt gesperrt.
- **Port 8100**: direkter Zugriff auf die Oberfläche am Ingress vorbei, ohne Passwort. Standardmäßig deaktiviert (Abschnitt Netzwerk).

## 0.4.0-beta7

- **Neben- und Hauptzeiten laut Zähler**: Tarif (HC oder HP) und Farbe jeder Halbstunde stammen aus dem tatsächlich gestiegenen Zählwerk, nicht mehr aus den Tempo-Zeiten (22 – 6 Uhr). Die 30-Min-Kurve, ihr grauer Hintergrund und das Sensorattribut `curves` folgen damit den von Enedis im Linky programmierten Zeitfenstern, einschließlich der saisonalen Fenster der Nebenzeitreform. Die Tempo-Zeiten dienen nur noch als Rückfall für eine Halbstunde ohne gemessenen Verbrauch. Die täglichen HC/HP-kWh und Kosten kamen schon aus den Zählwerken: sie ändern sich nicht.

## 0.4.0-beta6

- **Tariftyp FLEX** (EDF-Option Flex): die Kategorie jedes Tages (Normal, Sparsamkeit, Bonus) wird wie bei Tempo tageweise festgelegt, mit sechs Preisen (`flex_<normal|sobriete|bonus>_<hc|hp>`). Eine Einordnung als SEASONAL (Neben- und Hauptsaison) würde die Funktionsweise nicht abbilden und keinen Platz für Bonustage lassen. Der Typ wird von der Prüfung erkannt und im Reiter Tarife angezeigt. Der Prompt des KI-Modus verlangt ihn und reserviert SEASONAL für echte Kalendersaisons. Ein FLEX-Tarif ist einsehbar, wird aber noch nicht in der Kostenberechnung angewendet: dafür braucht es zuerst TIC-Messwerte eines Zählers mit Flex-Option.
- Mitgelieferter Katalog aktualisiert: 211 Raster, mit Beitrag Nr. 1 (EJP und drei EDF-Tarife Vert Électrique).

## 0.4.0-beta5

- **Mon offre** (Reiter Vertrag): alle aktiven Tarife des Anbieters werden in zwei Gruppen aufgeführt. „Offres Tempo“ sind anwendbar; „Autres offres“ sind nur einsehbar. Für jeden Tarif lassen sich Leistung wählen und Preise und Historie ansehen. Vorher erschienen nur Tempo-Tarife: bei Anbietern ohne Tempo enthielt die Liste nur „aucune offre Tempo“, und die Leistung blieb leer.
- Die Schaltfläche „Appliquer cette offre“ ist ausgegraut, wenn der Tarif nicht für einen Tempo-Zähler gilt, mit Erklärung darunter. Die Leistung des Zählers bleibt beim Anbieterwechsel vorausgewählt.

## 0.4.0-beta4

- **Quelle jedes Rasters**: die Quelle eines Beitrags (Links zu den offiziellen Rastern, Erhebungsdatum) wird von jedem hinzugefügten Raster getragen. Sie ersetzt nicht mehr die Quelle der gesamten Anbieterdatei, die bis dahin die Angabe zu ihren anderen Rastern behielt. Der Reiter Tarife zeigt sie unter jedem Tarif, mit anklickbaren Links.

## 0.4.0-beta3

Beiträge zum Katalog nach einem ersten echten Test (Issue Nr. 1 des Repositorys linky-tic-offres):
- **Ein Kontrollkästchen pro Tarif** im Prüfbericht. „Appliquer chez moi“ und „Proposer au catalogue commun“ übernehmen nur angehakte Tarife; ihre Schaltflächen zeigen die übernommene Anzahl. Standardmäßig sind bereits bekannte und verdächtige Tarife abgewählt und mit ⚠️ markiert (isolierter Preis bei einer Leistung, ignorierte Felder, HC/HP vertauscht, sinkender Grundpreis). Kein manuelles Bearbeiten des JSON mehr nötig, um einen Tarif auszuschließen.
- **Gruppierte Warnungen**: dieselbe Meldung für mehrere Leistungen eines Tarifs passt in eine Zeile, z. B. „Zen Estival, 3, 6, 9 … 36 kVA (9 Leistungen): ignorierte Felder …“. Auch der Bericht des öffentlichen Repositorys tut das und zeigt jetzt die Spalte „Reprises de la grille existante“.

## 0.4.0-beta2

Beiträge zum Katalog: Erkenntnisse aus einer echten KI-Antwort (Manus, EDF-Tarife).
- **Ein Beitrag entfernt nie mehr eine Leistung.** Ein Raster mit weniger Leistungen als das bestehende, etwa nur 3 und 6 kVA, weil die anderen für Neukunden „auslaufen“, behält die fehlenden Leistungen mit ihren aktuellen Preisen. Vorher löschte die Zusammenführung sie, obwohl Bestandskunden sie noch bezahlen. Die Prüfung nennt diese Leistungen, und die Tabelle zeigt eine Spalte „Reprises de la grille existante“.
- **Verschärfte Prüfung**: sie meldet einen isolierten Preis bei einer einzigen Leistung, wenn die anderen denselben Wert teilen (wahrscheinlicher Übertragungsfehler), und einen Grundpreis, der bei steigender Leistung sinkt.
- **„Déjà connue“**: ein Raster mit denselben Leistungen und Preisen wird als solches erkannt, auch wenn die KI eine „warning“ hinzugefügt hat.
- **Prompt des KI-Modus**: er stellt klar, nie eine noch bezahlte Leistung zu entfernen und kein Feld für einen Tarif zu erfinden, der mehr Preise hat, als sein Typ vorsieht („super creuses“-Stunden).

## 0.4.0-beta1

Wahl von Anbieter und Tarif sowie Beiträge zum gemeinsamen Katalog.
- **Tarifkatalog**: 15 Anbieter und 207 Raster mit Historie. Er wird im öffentlichen Repository [linky-tic-offres](https://github.com/Marlboro62/linky-tic-offres) veröffentlicht, mit dem Add-on ausgeliefert und einmal täglich heruntergeladen (Option `url_catalogue`).
- **Reiter Vertrag, „Mon offre“**: Wahl von Anbieter, Tarif und Leistung (standardmäßig die des Zählers). Das Add-on wendet Preise und Grundpreis jedes Zeitraums an, Historie inklusive, und berechnet alle Kosten neu. Bei einem umbenannten Tarif (Tarif Bleu → Tempo bei EDF) werden die früheren Raster übernommen. Da der Zähler auf Tempo steht, gelten nur Tempo-Tarife.
- **Datierter Grundpreis** (Tabelle `abonnement`): die Monatsseite nimmt den des Tarifs, sonst den mit dem Abschlag eingegebenen.
- **Reiter Tarife**: Katalog nach Anbieter und Typ durchsuchen, beendete Raster inklusive.
- **KI-Modus**: Prompt im Katalogformat, mit den bereits bekannten Tarifen. Das eingefügte JSON wird geprüft (Typen, Felder, plausible Preise, HC teurer als HP) und mit dem Katalog verglichen. Danach kann man:
  - **Appliquer chez moi**: sofortige Aufnahme in den lokalen Katalog, rückgängig machbar;
  - **Proposer au catalogue commun**: vorausgefülltes Issue im öffentlichen Repository, von einem Moderator freigegeben.

## 0.3.0

Neue Seite **Monatlich**: die Bilanz jedes Monats des Abrechnungszeitraums im Vergleich zum vom Anbieter eingezogenen Abschlag.
- Abschlag und monatlicher Bruttogrundpreis werden auf der Seite eingegeben, mit dem ersten betroffenen Monat (neuer Abschlagsplan: neue Zeile). Sie werden in der Datenbank gespeichert (Tabelle `mensualite`).
- Für jeden Monat: Datentage, kWh (HC/HP), blaue/weiße/rote Tage, Verbrauchskosten, Grundpreis, Summe, Abschlag, Differenz, laufender Saldo.
- Status: **Économie** (Summe mindestens 5 % unter dem Abschlag), **Normal**, **Dépassement** (mehr als 5 % darüber).
- Ein unvollständiger oder der laufende Monat wird anteilig aus den bekannten Tagen geschätzt.
- Saldo bis heute und geschätzte Nachzahlung am Periodenende (kommende Monate zu den Durchschnittskosten der bekannten Monate).
- Der Zeitraum folgt dem „Periodenbeginn“ der Seite Verbrauch (z. B. 13.10.).

## 0.2.0

Neue Seite **Verbrauch**, in kWh oder Euro (Umschalter oben auf der Seite):
- eine Karte pro Jahr oder pro Zeitraum ab einem gewählten Datum (z. B. 13.10. für eine Rechnung vom 13. Oktober bis 12. Oktober), mit der Veränderung zum gleichen Vorjahreszeitraum, HC/HP, Tagesdurchschnitt oder durchschnittlichem kWh-Preis;
- Aufteilung HC/HP und nach Tempo-Farbe für den gewählten Zeitraum (Tage, HC, HP, Summe, Anteil);
- Monatsvergleich je Kalenderjahr (Balken) und Monatsverlauf je Zeitraum (Linien);
- HC/HP pro Monat über gleitende 12 Monate oder die vorherigen 12 Monate;
- Spitzen der Höchstleistung pro Jahr, mit der Vertragsleistung.

Diagramme: gerundete Skalenstriche.

## 0.1.2

- Tempo-Farben: ein STGE- oder LTARF-Wert, der bei der Rückkehr des ZLinky (nach „unavailable“ oder „unknown“) erneut veröffentlicht wird, legt die Farbe des Tages nicht mehr fest. Laut ZLinky-Dokumentation sind STGE, LTARF und SMAXSN-1 schreibgeschützt (nicht meldbar): Home Assistant kann dann einen Wert vom Vortag erneut veröffentlichen.

## 0.1.1

- Höchstleistung: aus SMAXSN berechnet. Der ZLinky veröffentlicht SMAXSN-1 nicht erneut, das mehrere Tage eingefroren bleiben kann (4160 VA vom 6. bis 8. Dezember, obwohl das Maximum am 6. bei 5790 VA lag); es dient nur noch als Rückfall für einen Tag ohne SMAXSN-Messwert, und nur wenn es sich geändert hat.
- Beim Start wird die in 0.1.0 berechnete Höchstleistung gelöscht und alle Tage neu berechnet (vollständiger Import neu gestartet, ohne Duplikate).
- Dashboard: kein einzelnes „·“ mehr am Zeilenende, wenn die Jahresveränderung unbekannt ist.

## 0.1.0

Erste Version.

- Lesen der Entitäten des LiXee ZLinky (ZHA) über die WebSocket-API von Home Assistant, in Echtzeit.
- Import des Home-Assistant-Verlaufs beim ersten Start (Zählerstatistiken, detaillierter Verlauf), dann Nachholen bei jedem Neustart.
- Integrierte PostgreSQL-Datenbank in `/data`, nie bereinigt.
- HC/HP-Tage je Tempo-Farbe, Tempo-Farben (STGE, LTARF, Zählwerke), Kosten mit datiertem Preisraster, Höchstleistung mit Uhrzeit, 30-Min-Kurve (CCASN).
- Sensor für die Karte content-card-linky-new.
- Externe Statistiken für das Energie-Dashboard.
- Weboberfläche auf Französisch über Ingress.
