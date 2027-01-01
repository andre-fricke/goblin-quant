# GoblinQuant

Handelsassistent für WoW Forever · EU PvP · Horde · englischer Client

## Positions · 0.5.16 · erster Praxistest

WoW ganz beenden, über die Mac-App aktualisieren und die Synchronisierung abwarten. Zuerst ohne Kauf im AH auf **Positions** klicken. Der Stand des Handelsbuchs muss mit `/gq ledger` übereinstimmen. Das Fenster lässt sich verschieben und mit `/gq positions` erneut öffnen. Keine Probe-Befehle für neue Positionen erforderlich.

1. Im englischen Client am bestätigten Horde-AH mit **Character** prüfen. Nur bei einem separat freigegebenen Handel auf **Track** klicken. Menge und Gesamtpreis müssen exakt passen. Bei abweichendem Preis abbrechen. **Forget** und **Sure?** entfernen die Nachverfolgung ohne Buchung.
2. Am Briefkasten auf **Select** beim passenden Beleg klicken. Erst nach der Abholaufforderung nur diese Ware nehmen. Briefkasten offen halten. Kein Open All, Reload oder sonstiger Goldtransfer. Abholung innerhalb von drei Minuten abschließen.
3. Am AH den Artikel nach der Abholung neu suchen. Bei **HOLD** zum angegebenen Zeitpunkt oder beim nächsten Besuch prüfen. Bei **LIST NOW** den vollständigen Posten zum angegebenen Stückpreis für zwei Stunden vorbereiten. **Watch** anklicken, vor Ablauf manuell einstellen und vier Sekunden warten. Die tatsächliche Laufzeit prüft der Assistent nicht.
4. Bei Eingang der Zahlung wieder **Select** klicken, ausschließlich die angezeigte Zahlung abholen und die Beträge mit der Rechnung abgleichen. Nur bei Übereinstimmung innerhalb von drei Minuten **Confirm** drücken. Das Handelsbuch zeigt den realisierten Saldo aller bestätigten Verkäufe.
5. Bei **REVIEW** anhalten. Bis zu sechs verschiedene Artikel pro Charakter, je ein vollständiges Los. Nur eindeutige AH-Post. Private Post, Teilverkäufe, Rückläufer und gemischter Bestand können den Ablauf blockieren. Getestet mit simulierten Ereignissen. Der Nachweis im Forever-Client steht aus.

## Bisheriger Einzeltest · 0.5.15

Bei einer noch nicht abgeholten Zahlung aus 0.5.14 das aktive Los behalten. Mit demselben Charakter zuerst `/gq ledger` prüfen. Bei passendem Los im Status `posted` den geschlossenen Briefkasten mit `/gq probe mail` neu prüfen und innerhalb von 30 Sekunden öffnen. Nur bei eindeutigem Beleg und Abholhinweis das Geld nehmen. Briefkasten schließen, mit demselben Befehl erneut prüfen und öffnen. Bei passendem Goldzugang den angezeigten Bestätigungsbefehl innerhalb von drei Minuten nach dem ersten Scan eingeben. Keine weiteren Goldbewegungen und kein Reload in diesem Zeitfenster. Bei REVIEW anhalten. Die Prüfung gleicht bezahlte und erstattete Kaution getrennt ab.

`/gq ledger` zeigt pro Charakter die Zahl der bestätigten Verkäufe, das Nettoergebnis in Kupfer, den letzten Verkauf und das aktive Testlos. `/gq ledger show AUKTIONSNUMMER` zeigt einen früheren Eintrag. Alte Diagnoseberichte werden nicht rückwirkend gebucht.

Nur für ein vollständig beobachtetes Testlos mit einzelner Verkaufspost. Nach der manuellen Abholung erneut mit `/gq probe mail` prüfen und den angezeigten Bestätigungsbefehl nur bei korrekter Zuordnung eingeben. [Ablauf und Grenzen](ui/addon/GoblinQuantProbe/README.md). Diagnose und Handelsbuch sind von der Mac-Simulation getrennt.

## Ein Addon ab 0.5.12

WoW beenden. Im Mac-Menü **GQ → Check for Updates… → Install v0.5.16…** wählen. Nach dem Neustart der App die Synchronisierung mit dem bereits verbundenen Forever-Ordner abwarten. Die App installiert die Diagnose zusammen mit dem Hauptaddon. Beim ersten Wechsel WoW vollständig neu starten, damit die zusätzlichen Dateien und gespeicherten Variablen geladen werden. Im Addon-Menü genügt **GoblinQuant**. Die alte **GoblinQuant Probe** kann deaktiviert bleiben.

Mit `/gq info` die Version prüfen und `/gq probe lot` aufrufen. Ohne neues Testlos erscheint „No tracked lot.“. Die früheren Diagnoseberichte und Testlose bleiben beim separaten Addon. Ein dort begonnenes Testlos zuerst dort abschließen.

Die [Testanleitung](ui/addon/GoblinQuantProbe/README.md) beschreibt den freiwilligen Test. Kauf, Einstellung und Postabholung erfolgen von Hand. Die Diagnose wird nur auf Anforderung aktiv.

## Lohnt sich der Gang zum Auktionshaus? · 0.5.11

- **GQ 🟢 3** bedeutet, dass es drei Artikel zum Preisabgleich gibt. Die Zahl bezieht sich auf die in Settings gewählte Liste, maximal 24 Artikel. Eine grüne Anzeige ist keine Kaufempfehlung.
- **GQ ⚪** bedeutet, dass die Liste leer ist. Kein Besuch nötig.
- **GQ …** bedeutet, dass noch keine verwertbare Liste vorliegt. Unter Trading steht der Grund.
- **GQ ✓** erscheint bei vollständig geprüftem V3-Plan. Beim Kopieren des Berichts erscheint das Häkchen auch kurz als Bestätigung. Der Pfeil ↑ kündigt separat ein App-Update an.

Die Anzeige aktualisiert sich im Hintergrund. Nach einem Update mit verbundenem Forever-Ordner die Mac-Synchronisierung abwarten und in WoW einmal `/reload` ausführen. Die leere V3-Liste meldet jetzt „No new purchases“. Das Addon sieht immer die zuletzt geladene Referenz. Nach einem neuen Mac-Import lädt `/reload` die aktualisierte Liste.

**Research → Adaptive V2 vs V3** zeigt tägliche Zwischenstände zweier fester Wochen. Jeder Durchlauf startet bei 100g. Die erste Auswertung erscheint nach dem ersten vollen Tag mit dem nächsten frischen Import. Details und Bewertungskriterien stehen im [Konzept](CONCEPT.md). Alle Ergebnisse sind simuliert.

## Adaptive V3 im Auktionshaus prüfen · 0.5.9

1. Im GQ-Menü **Connect WoW Forever…** prüfen. Bei verbundenem Ordner schreibt die Mac-App das Addon und die Referenz. Bei manueller Installation das Addon über **Trading → In-game check** aktualisieren. Für den Rückimport ist der verbundene Ordner erforderlich.
2. Unter **Settings → AH price check source** ausdrücklich **Adaptive V3** wählen. Das gilt für die automatische Liste und beide Kopierfunktionen unabhängig von der Depotansicht. Die allgemeine Liste bleibt die Voreinstellung. Bei fehlender V3-Entscheidung oder null Käufen gibt es keine Ersatzliste.
3. Für die automatische Prüfung die Synchronisierung abwarten, WoW neu starten und am normalen Horde-AH auf EU PvP mit `/gq auto` prüfen. Bei neuem Marktstand die Referenz nach dem Schreiben mit `/reload` neu einlesen. Alternativ einen frischen Code über **Copy AH list** in `/gq` einfügen, den Markt bestätigen und **Check list** drücken.
4. Zum Vergleich mit einem festen Budget **100g** im Addon wählen. Nach der Prüfung ausloggen oder `/reload` ausführen. Die Mac-App liest die gespeicherten Scans. Unter **Trading → In-game check → Last V3 scan** stehen Zeit, Build, Budgetmodus und Stückzahlen. Beim eingerichteten privaten Sync enthält auch auction-house.json den Abgleich.

Der Test ist rein lesend. „Full“ oder „Partial“ bedeutet, dass verfügbare fremde Angebote innerhalb von Preis, Menge und Addon-Limits lagen. „Unavailable“ bedeutet, dass unter diesen Bedingungen keine Zuteilung möglich war. „Unchecked“ kennzeichnet fehlende Nachweise einschließlich Zeitüberschreitungen und abgelaufener Referenzen. Das ist keine Kauf- oder Verkaufsbestätigung. Bei alter Referenz können noch reine Livepreise erscheinen.

## Dashboard ab 0.5.8

- **Trading** öffnet das ausgewählte Simulationsdepot. Bei laufender Automatik sind keine manuellen Buchungen nötig. „In-game check“ und „Copy AH list“ verwenden die in Settings gewählte Prüfliste unabhängig vom Depot.
- **Simulation** vergleicht sechs Strategien mit unterschiedlichen Startzeiten. „Copy Report“ exportiert weiterhin alle Depots. Detailwerte sind aufklappbar.
- **Research** enthält Besuchszeiten, Ursachenanalyse und Backtests. Die offenen Bereiche bleiben bei der automatischen Aktualisierung erhalten.
- **Settings** steuert die Automatik für alle Depots und den manuellen Marktimport. Die festen Regeln sind zur Information sichtbar. Updates bleiben im GQ-Menü des Mac.

**v0.5.15** bietet Updates über das GQ-Menü und simuliert standardmäßig in acht getrennten Depots automatisch Käufe und Verkäufe. Der Hintergrundimport läuft unabhängig vom Browser. Das Addon ergänzt die Preisprüfung im Spiel und das lokale Handelsbuch. Alle Buchungen der Mac-Depots sind Simulationen.

## Warum hat Conservative so abgeschnitten?

**Conservative · What drove the result?** prüft die besten Zeitpläne für einen, zwei und drei Besuche aus der ersten verfügbaren abgeschlossenen Suche. Bei aktiver Automatik und frischem Markt verwendet 0.5.7 auch ein gespeichertes Ergebnis aus 0.5.6. Es ist kein Reset erforderlich. Der Zeitplan bleibt in dieser Auswertung fest, während die tägliche Suche weiterhin andere Zeiten finden kann.

Klappe einen Zeitplan auf. Du siehst pro Item das realisierte Ergebnis, den Beitrag inklusive gedeckeltem Restbestand, verlorene Kautionen und offene Einkaufskosten. Die Tageszahlen ordnen Gewinne dem simulierten Verkauf und Kautionsverluste dem Ablauf zu. Pro Kauf zeigt die Tabelle, welche Menge Adaptive, V2 und V3 zur selben Uhrzeit gekauft hätten oder welcher Filter den Kauf verhinderte.

**Without top 3** wiederholt den Handel mit neu verteiltem Budget ohne die bis zu drei stärksten positiven Items. **5% sales cap** halbiert separat die Obergrenze für den simulierten Absatz von 10 auf 5 Prozent des anrechenbaren Stundenvolumens. Beide zeigen Endvermögen aus je 100g. Die Zahl vollständig verkaufter Positionen nach 24, 48 und 72 Stunden ist eine Modellmessung. Echte Verkäufe sind damit nicht bestätigt.

**Later data** vergleicht dieselben Zeiten mit 20 Uhr und 9 plus 20 Uhr in Europe/Berlin. Die Auswertung beginnt mit der Festlegung auf dem Mac und verwendet danach neu beobachtete Marktstände. Nach 24, 48, 72 und 168 Stunden erscheint jeweils der zuletzt verfügbare Zwischenstand. Die Details stehen bei eingerichtetem privatem Sync auch in simulation.txt.

## Welche Uhrzeiten lohnen sich im Rückblick?

Beim Update auf 0.5.6 wird ein noch aus 0.5.4 stammender Tagesvergleich ohne gespeicherten Berechnungszeitpunkt einmal neu erstellt. Lass die App bei eingeschalteter Automatik und frischem Markt geöffnet. Ein Zurücksetzen der Datenbank ist nicht erforderlich.

**Best historical visit times · Berlin** vergleicht pro Strategie 24 Einzelstunden, 276 Paare und 2.024 Dreierkombinationen. Die Uhrzeiten gelten jeden Tag in Europe/Berlin. Bei aktiver Automatik startet die Berechnung nach dem täglichen Marktvergleich mit höchstens sieben Tagen Archiv. Das Dashboard zeigt den Fortschritt. Nach 24, 300 und 2.324 Zeitplänen stehen die jeweiligen Ergebnisse auch im nächsten eingerichteten privaten Export. Der erste Lauf kann mehrere Minuten dauern. Bei einem Neustart innerhalb desselben Tagesfensters verwendet die App die gespeicherten Zwischenergebnisse.

Die Tabelle zeigt das höchste gedeckelte Endvermögen aus 100g, simulierten realisierten Gewinn, verlorene Kautionen, gebundenes Kapital, Käufe und erneute Postings. Die Zusatzzeile behält die beste bisherige Uhrzeit bzw. das beste bisherige Paar bei und zeigt, wie viel ein zusätzlicher Termin über das ganze Fenster gebracht hätte. Ein negativer Betrag ist möglich. Der frei gewählte beste Dreierplan kann ganz andere Zeiten enthalten.

Vergleiche auch die Zahl der tatsächlichen und verpassten Termine. Teilweise erfasste Tage können einzelne Stunden begünstigen. Der höchste Wert aus Tausenden Tests ist ein historischer Befund. Er sagt wenig darüber aus, ob sich diese Zeiten in einer neuen Woche bewähren. Die App übernimmt keinen Gewinner in den laufenden Handel.

## Wie oft lohnt sich ein AH-Besuch?

**How often to visit the AH?** vergleicht im täglichen Markt-Backtest alle frischen Marktstände mit einem Besuch um 20 Uhr und zwei Besuchen um 9 und 20 Uhr (Europe/Berlin). Jede Variante startet mit 100g pro Strategie. Die Tabelle zeigt gedeckeltes Vermögen, realisierten simulierten Gewinn, Käufe und erneute Postings. Verpasste Termine wegen fehlender frischer Daten zählen separat. Die erste Berechnung nach dem Update startet bei aktiver Automatik, frischem Markt und mindestens 24 verwertbaren Marktständen der letzten sieben Tage. Die Ergebnisse erscheinen auch im bereits eingerichteten privaten Bericht.

Eigene Zeiten testest du über **Backtest strategies → Historical deposits → AH visits**. Wähle **Once daily**, **Twice daily** oder **Three times daily**, gib volle Stunden von 0 bis 23 in aufsteigender Reihenfolge ein und klicke **Run backtest**. Das ändert keine laufenden Depots. Die Auswahl gilt für den manuellen Test. Die tägliche Tabelle verwendet weiterhin die festen Vergleichszeiten.

Der Test unterstellt, dass du Käufe in derselben Sitzung abholst und direkt wieder einstellst. Aktive Auktionen können auch offline verkaufen. Abgelaufene Ware wartet auf den nächsten Besuch. Die tatsächliche Dauer, Postlaufzeit und Verfügbarkeit am AH bleiben offen. Es gibt keine automatische Spielaktion.

## Kautionsrisiko und Marktvergleich ab 0.5.3

**Adaptive V3** und **Waylaid Crates** starten mit dem nächsten frischen, noch unverarbeiteten Marktstand. V3 sortiert nach erwartetem Nettoertrag der ersten Auktion. Der Crate-Test verwendet dieselbe Rechnung nur für Waylaid Crates. Beide begrenzen erkannte Gruppen auf 20g Einkaufskosten aus dem 100g-Depot. Im Crate-Test bleiben daher mindestens 80g des Startkapitals außerhalb des Warenbestands. Die Vorschau zeigt Stichprobe, geschätzte vollständige Verkäufe und Kautionsrisiko. **P&L by group and purchase time** schlüsselt Ergebnisse nach Warengruppe, Wochentag und Sechsstundenfenster des Kaufs auf (Europe/Berlin).

**Daily market replay** berechnet bei aktiver Automatik ab 24 frischen Marktständen einmal pro UTC-Tag die letzten bis zu sieben Tage für alle sechs Vergleichsstrategien. Je Strategie konkurrieren sämtliche Artikel um dieselben 100g. Die Ergebnisse stehen im Dashboard und bei aktiviertem privatem Sync in simulation.txt. **Backtest strategies → Historical deposits** ist für manuelle Markttests vorausgewählt. Es gelten die archivierten Händlerwerte je Marktstand. Fehlt der Wert, entfällt der Kauf. Der Replay verwendet nur vorhandene Marktstände. Tage mit Datenlücken sind eingeschränkt vergleichbar. Manuelle Abfragen bleiben lokal.

## Adaptive V2 und Archivvergleich ab 0.5.2

Nach dem Update startet **Adaptive V2** beim nächsten neuen Marktstand mit 100g einschließlich 20g Reserve. Alle bisherigen Depots laufen weiter. Für einen fairen Vergleich die Entwicklung ab dem V2-Start betrachten. Die bestehenden Portfolios haben einen zeitlichen Vorsprung.

**ETA ×** zeigt, wie stark die bisherigen simulierten Adaptive-Verkäufe die geschätzte Verkaufsdauer verlängern. Bei dünner Datenlage bleibt der Faktor 1. V2 begrenzt die Menge bei bekannter Absatzrate auf etwa 24 Stunden und reduziert sie zusätzlich bei auffälligen Ereignispreisen oder Preisspitzen. Näheres steht in CONCEPT.md.

**Daily archive** läuft bei aktiver Automatik und frischem Markt im Hintergrund. Jeder Artikel mit mindestens 24 verwertbaren Stunden in den letzten sieben Tagen kommt einmal je UTC-Tag an die Reihe. Der Fortschritt wird lokal gespeichert. Jeder Test verwendet ein eigenes Startkapital pro Strategie und Artikel, 5 % Gebühr und 0c Kaution. Die Anzeige mittelt die gedeckelten Renditen über vergleichbare Artikel einschließlich der Fälle ohne Kauf. Sie ist keine Rendite eines gemeinsamen Depots. Beim privaten Export erscheint die Zusammenfassung in simulation.txt.

## Auswertung ab 0.5.1

Realized per gold-hour zeigt den realisierten Gewinn in Kupfer je investiertem Gold und Stunde. Auch unverkaufte Stücke binden Kapital. Open zeigt die überlappenden Altersgrenzen ab 24, 48 und 72 Stunden. No fills erfasst offene Käufe ab 24 Stunden ohne einen einzigen Teilverkauf. Die ETA-Auswertung trennt abgeschlossene Käufe von überfälligen Restmengen.

Bei aktivierter privater Synchronisation enthält simulation.txt auch die automatischen Itemstudien und die letzten Fehler der Detailabrufe. Die Versionsangabe engine 0.4.7 bezeichnet die unveränderten Handelsregeln.

## Auswertung ab 0.5.0

Die Vergleichskarten zeigen den gedeckelten Depotwert. At ask bleibt mit der bisherigen Kurve vergleichbar. Vendor exit schätzt den Erlös bei sofortigem Händlerverkauf. Unter Item P&L erscheinen Preiswarnungen und Hinweise für die optionalen Eventfenster in calendar.json.

Unter Market analysis einen Artikel wählen und für die Mengenanalyse möglichst 30 Tage einstellen. Die Anzeige nennt vollständig verkaufte Testmengen je beobachtetem Zeitfenster. Bei aktiver Simulation erscheint im Hauptfenster automatisch der letzte geeignete Einzelartikel-Backtest. Er verwendet lokale API-Daten und keine Kaution. Die öffentliche API wird dafür nicht zusätzlich abgefragt.

Lokale Prüfung mit `python3 -m unittest` und `node --test test_windows.js test_navigation.js`. Node wird nur für den separaten JavaScript-Test benötigt.


## Schlüsselbund und Updates ab 0.5.14

Die private GitHub-Synchronisierung verwendet denselben Eintrag im Anmeldeschlüsselbund wie bisher. Beim ersten Zugriff nach dem Wechsel kann macOS einmalig **GoblinQuantKeychain** für **com.goblinquant.desktop.sync** anzeigen. Bei diesem erwarteten Dialog der installierten App „Always Allow“ wählen. Keine allgemeine Freigabe erteilen. Ohne private Synchronisierung ist keine Aktion nötig.

GoblinQuantKeychain gehört zur App und läuft nur während des Zugriffs. Der Test im Alltag ist abgeschlossen, wenn nach dem nächsten regulären Update neue Berichte ohne erneute Abfrage synchronisiert werden. Bei erneutem Dialog den angezeigten Programmnamen und die Versionen festhalten. Kein Passwort oder Token weitergeben.

Für Builds ab 0.5.15 wird die signierte Komponente aus dem öffentlichen Paket v0.5.14 unverändert übernommen. Die Versionsbasis beibehalten. Änderungen an keychain.m benötigen eine geplante neue Basis und ggf. erneute Freigabe. Bei unerreichbarer Basis oder ungültiger Signatur bricht die Veröffentlichung ab.

### Einmalige Einrichtung durch den Repository-Administrator

Im vertrauenswürdigen Checkout auf dem Mac mit angemeldeter GitHub CLI `bash signing-identity.sh` ausführen. Das Skript erzeugt ein eigenes Code-Signing-Zertifikat mit zehn Jahren Laufzeit. Den privaten Schlüssel samt Zertifikat übergibt es als **GQ_MAC_IDENTITY** per Standardeingabe an GitHub Actions Secrets im Code-Repository. Temporäre Dateien werden beim Beenden entfernt. Die GitHub CLI benötigt Administratorzugriff auf das Code-Repository. Der Token der App für das Daten-Repository bleibt davon unabhängig.

Das Skript startet nach der ersten Einrichtung den Release-Workflow auf main. Existiert das Secret bereits, wird es nicht überschrieben. Bei einem abgebrochenen Workflow mit bestehendem Secret den Lauf über `gh workflow run release.yml --repo andre-fricke/goblin-quant --ref main` erneut starten, sofern die Version noch nicht veröffentlicht wurde. Niemals Schlüsseldateien oder Token ins Repo oder in den Chat kopieren.

Das Secret lässt sich nach dem Hochladen nicht zurücklesen. Löschung, Verlust oder Ablauf des Zertifikats erfordern eine geplante Umstellung mit separater Prüfung der neuen App und erneuter Schlüsselbundfreigabe. Schreibzugriff auf die Release-Workflows nur vertrauenswürdigen Personen geben.

## Installation auf Apple Silicon

[Aktuelle Mac-ZIP herunterladen](https://github.com/andre-fricke/goblin-quant/releases/latest/download/GoblinQuant-arm64.zip) · [Alle Versionen und Prüfsummen](https://github.com/andre-fricke/goblin-quant/releases)

1. Die ZIP über den Download-Link laden. Eine GitHub-Anmeldung ist nicht erforderlich.
2. `GoblinQuant-arm64.zip` entpacken. Die Datei `GoblinQuant.app` nach **Applications** verschieben. Vor einem Update den alten Prozess über **GQ → Quit GoblinQuant** beenden und die geschlossene Datenbank sichern.
3. Die App starten. Sie öffnet das lokale Dashboard im Standardbrowser. Über **GQ → Open Dashboard** lässt es sich erneut öffnen. **Start at Login** ist optional. Der Login-Start kann eine Freigabe in den Systemeinstellungen erfordern.
4. **Auto paper trading · All portfolios** zeigt an, dass alle Depots aktiv sind. Nach dem ersten frischen Snapshot erscheinen die simulierten Käufe direkt unter **Positions**. Der Browser darf geschlossen werden. Der Mac muss wach sein und GQ muss laufen.

### Automatischer Preisabgleich und privater Export ab v0.4.3

1. WoW schließen. **GQ → Connect WoW Forever…** öffnen und den echten Ordner `_forever_` wählen. Die App installiert und aktualisiert das Addon. **Watchlist ready** abwarten.
2. Optional einen [Fine-grained Token](https://github.com/settings/personal-access-tokens/new) erstellen. Unter **Only select repositories** ausschließlich das private Daten-Repo **goblin-quant-data** auswählen. **Contents → Read and write** setzen. Token ausschließlich in **GQ → GitHub Sync…** eingeben. Die App nutzt den macOS-Schlüsselbund. Bei Ablauf einen neuen Token eintragen.
3. Im englischen WoW Forever einmal am normalen EU-PvP-Horde-AH in Thunder Bluff, Orgrimmar oder Undercity mit `/gq auto` den Realm bestätigen. Bei leerem Realmnamen nutzt das Addon die Realm-ID oder bindet die Freigabe an diesen Charakter. Das startet die erste Abfrage und aktiviert den Start bei weiteren Besuchen. Im automatischen Modus steht oben **Automatic watchlist**. Mit `/gq off` abschalten. Keine Käufe.

Neue Listen werden beim Login oder Reload geladen. Nach 90 Minuten bleiben nur Livepreise. Ein regulärer Logout oder freiwilliges `/reload` schreibt bis zu 30 abgeschlossene Listenprüfungen. Der Mac prüft die Datei etwa alle zehn Sekunden. Bei mehreren Account-Dateien pausiert der AH-Export. Ein Absturz vor dem Speichern kann Ergebnisse kosten.

Die Simulation wird pro Marktstand in **simulation.txt** exportiert, die gespeicherten Scans in **auction-house.json**. Bei aktiviertem Sync liegen Kopien neben der lokalen Datenbank. Beide Berichte enthalten Beträge in Kupfer oder als Gold, Silber und Kupfer. Git speichert ältere Stände. Das Repo muss privat bleiben. **GitHub Sync… → Disconnect** beendet Uploads und entfernt den Schlüssel lokal. Die Berichte bleiben erhalten. **Connect WoW Forever… → Disconnect** beendet die Ordnerüberwachung. Das Addon bleibt installiert.

### Manueller Preisabgleich als Alternative

1. Im Dashboard **In-game check → Download GoblinQuant addon** wählen. Das ZIP enthält den Ordner GoblinQuant. Diesen bei beendetem Spiel in den WoW-Ordner unter `_forever_/Interface/AddOns/` entpacken. Das Ergebnis muss `_forever_/Interface/AddOns/GoblinQuant/GoblinQuant.toc` sein. Mac-App und Addon werden getrennt installiert. Bei neuen Addon-Versionen den Download wiederholen.
2. Im englischen WoW-Forever-Client mit einem Horde-Charakter auf EU PvP anmelden. Mit `/gq info` Build, Interface und erkannte Funktionen prüfen. Das normale Horde-AH öffnen. Keine neutrale Auktion verwenden.
3. Im Dashboard **Copy AH list** anklicken. Alternativ unter **In-game check** eine einzelne Commodity auswählen und **Copy code** verwenden. Das Addon ab v0.4.2 liest das neue GQ3-Format. Der Code gilt maximal zehn Minuten und endet spätestens 90 Minuten nach dem Marktstand.
4. Im Spiel `/gq` eingeben, Code einfügen, EU PvP Horde bestätigen und **Check list** anklicken. Die Abfragen erfolgen nacheinander. **Stop** bricht ab. Ergebnisse bleiben bis zu 30 Sekunden nach Abschluss und höchstens bis zum Codeablauf sichtbar.
5. Mit **Character**, **10g**, **50g**, **100g** und **500g** zwischen vorhandenem Gold und virtuellen Beträgen wechseln. Ein Klick auf eine Checkbox nimmt das Item aus der Planung oder wieder auf. Die Neuberechnung verwendet die bereits vorliegenden Angebote. Dadurch sind mehrere Budgetvergleiche ohne weitere Abfrage möglich. Kein Kauf und keine Änderung der Testdepots.

**Apply** übernimmt die fünf Prozentwerte und speichert sie als Addon-Einstellungen. **Defaults** stellt 20 % Reserve, 10 % pro Item, 5 % für hohes Risiko, 20 % Mindest-ROI und 5 % angenommene AH-Gebühr wieder her. Alle Grenzen beziehen sich auf das gewählte Gesamtbudget. Die Risikogrenze darf die normale Itemgrenze nicht überschreiten. Die Mindest-ROI kann zwischen 0 und 999 liegen, die übrigen Werte zwischen 0 und 100.

**Qty / plan** vergleicht die zugeteilte Menge mit der maximalen Kandidatenmenge. **Snapshot** und **Live min** vergleichen den letzten lokalen Angebotspreis mit der günstigsten fremden Preisstufe. **Sell target** ist der angenommene Wiederverkaufspreis. Die Kosten umfassen alle benötigten Preisstufen. **Est. profit** und **ROI** setzen den vollständigen Verkauf zum Zielpreis abzüglich Gebühr voraus. **ETA** schätzt die Dauer anhand der API- und Archivdaten. Ein Strich signalisiert fehlende Daten oder keine Zuteilung. Der Tooltip zeigt unter anderem Preisänderung, Limit, durchschnittlichen Einkaufspreis und Alter der Abfrage. Bei mehr als acht Items blättern **Prev** und **Next** durch die Liste.

Bei Fehlern den Text von `/gq info` und die Meldung im Fenster festhalten. Die Offline-Tests des gepackten Addons lassen sich mit Python, dem optionalen Paket `lupa` und `python verify_addon.py` ausführen.

### Marktanalyse und Backtesting

Die erste frische Antwort des [Marktüberblicks](https://auctionhouse.tk.gg/data/) liefert bis zu 24 Stunden. Adaptive kann damit sofort arbeiten. Bei Lücken oder ungeeigneten Angeboten bleibt ein Kauf aus. Die Mac-App ergänzt priorisierte Items einzeln im Hintergrund. Der untere Dashboard-Rand zeigt die Zahl der gespeicherten Itemhistorien und das letzte Abrufresultat.

- **Market analysis → Request 30 days** priorisiert ein aktuell gelistetes Handelsgut. Der Auftrag bleibt den Abrufgrenzen unterworfen. Nach dem Abruf die Ansicht erneut öffnen. Die App ruft bis zu 720 Stunden und die verfügbaren Tageskerzen ab. Bereits geladene Reihen werden frühestens nach sechs Stunden aktualisiert. Die ersten Vergleiche laufen parallel weiter.
- **Backtest this item** simuliert nur das gewählte Item aus seinen gespeicherten API-Stunden. **Backtest strategies** vergleicht den jeweils tatsächlich archivierten Gesamtmarkt. Ein ausgewähltes Item ist kein repräsentativer Markt. **Loss / unit per 24h (c)** setzt einen hypothetischen Depositverlust in Kupfer pro unverkaufter Einheit und vollem 24-Stunden-Intervall an. Standardwert 0 bei Einzelstudien oder ausgeschalteten **Historical deposits**.
- Das Diagramm unterscheidet relative Zeitfenster des Überblicks, exakte API-Stunden und lokal erfasste Snapshots. Die Absatzaufteilung gilt nur für vergleichbare Stunden. Die historischen Werte sind Schätzungen des Anbieters. Der vollständige Markt und die darin fehlenden Stunden bleiben separat erkennbar.
- Optional lassen sich eigene bekannte Raid-, Reset- und Eventfenster in `~/Library/Application Support/GoblinQuant/calendar.json` hinterlegen. JSON-Array mit Einträgen wie `{"kind":"raid","start":"2026-12-20T19:00:00+01:00","end":"2026-12-20T22:00:00+01:00"}`. Beispielzeit frei gewählt. Erlaubt sind raid, reset und event. Für jeden Termin ein Eintrag mit Zeitzone. Zum Deaktivieren `[]` speichern. Übernahme beim nächsten Markt-Poll. Ohne Konfiguration ist kein Kalender erforderlich.
- Archiv, Kalender und Entscheidungsprotokolle bleiben auf dem Mac. Die optionale GitHub-Synchronisierung überträgt weiterhin nur die beiden Berichte. Vor einem manuellen Versionswechsel die Datenbank und das Replay-Journal sichern.

**Market analysis** öffnet die Suche nach Itemname oder ID. Alternativ einen Itemnamen in **Watchlist**, **Positions** oder **Item P&L** anklicken. Die Detailansicht übernimmt dann Zielpreis und Menge. Bei freier Suche dient der letzte Angebotspreis als Ziel. **Qty** ändert nur die geschätzte Verkaufsdauer. Im Chart mit Maus, Touch oder Pfeiltasten die Stundenwerte ansehen. Die beiden Zeitangaben unten vergleichen lokale Uhrzeiten anhand von Angebotspreisen. Für das Verkaufsfenster zählen nur Stunden mit positivem geschätztem Umsatz. Bei zu wenigen Vergleichstagen erscheint ein Hinweis. **Slow mover** markiert offenen Bestand ab 24 Stunden seit Einkauf.

**Backtest strategies** öffnet eine isolierte Simulation. 24 Stunden, 3, 7 oder 30 Tage wählen, optional **Min ROI %** zwischen 0 und 100 ändern und **Run backtest** anklicken. Die drei Strategien starten jeweils mit 100g einschließlich 20g Reserve. Die Anzeige nennt den tatsächlich verfügbaren Zeitraum, Lücken und ausgeschlossene Snapshots. Es werden mindestens zwei verwertbare Stände benötigt. Längere Zeiträume können einige Minuten dauern. Backtests verändern weder laufende Depots noch Handelsregeln. Das lokale Journal `market.sqlite3.replays.sqlite3` speichert die Entscheidungsprotokolle getrennt von den Depots. **Copy Report** enthält eine eigene ETA-Auswertung der laufenden Simulation.

### Dashboard-Adresse

Standardmäßig öffnet GQ [http://127.0.0.1:50701/](http://127.0.0.1:50701/). Diese Adresse lässt sich als Lesezeichen speichern. Unter **GQ → Dashboard Port…** eine Nummer von 1024 bis 65535 eingeben und **Apply** wählen. **Use Default** setzt den Port auf 50701 zurück. Nach einem erfolgreichen Wechsel öffnet sich die neue Adresse sofort. Den alten Tab schließen und das Lesezeichen bei Bedarf anpassen. GQ behält den Port bei Neustarts und Updates bei.

Ist der gewünschte Port belegt, bleibt das bisherige Dashboard aktiv. Bei einem Konflikt direkt beim Start läuft der Import weiter. Im Dialog einen freien Port auswählen oder nach Freigabe des Ports **Apply** wählen. Nach Abbruch öffnet **Open Dashboard** den Dialog erneut.

### Automatischen Ruhezustand verhindern

**GQ → Keep Mac Awake** einmal einschalten. **Active** bedeutet, dass die App den automatischen Ruhezustand bei Inaktivität verhindert. **Waiting for AC power** zeigt an, dass die Funktion eingeschaltet ist und auf Netzstrom wartet. Der Haken steht für die gespeicherte Auswahl. Die App prüft die Stromversorgung beim Einschalten und regulär alle zehn Sekunden. Erneutes Anklicken deaktiviert die Funktion. Bei **Unavailable** oder **Release pending** versucht die App es erneut und schreibt Details in market.log.

Display und Sperrbildschirm können sich wie gewohnt abschalten bzw. aktivieren. Für den Dauerbetrieb das MacBook am Netzteil mit geöffnetem Deckel betreiben. Zuklappen oder manuelles Versetzen in den Ruhezustand kann die Importe unterbrechen. Solange die Option aktiv ist, bleibt der Mac auch bei pausierten Handelsbuchungen für Marktimporte wach. Beim Beenden gibt die App den Schutz frei. Die Auswahl bleibt bei Neustarts und Updates erhalten.

### Alle Depots mit einem Klick auswerten

**GQ → Copy Report** kopiert den Bericht direkt über die Menüleiste. Das funktioniert auch bei geschlossenem Dashboard. Alternativ im Dashboard **Copy Report** anklicken. Wenn der Browser die Zwischenablage blockiert, erscheint der markierte Text zum Kopieren mit **⌘C**. Mit **⌘V** kannst du ihn in einen Chat oder einen Texteditor einfügen. Die App verschickt den Bericht nicht.

Der Bericht enthält die gespeicherten Werte aller Depots unabhängig von Suchfilter und Ansicht. Er zeigt Marktstand und Datenlücken, offene und verkaufte Mengen je Einkauf, Einstand, Ziel, letzten Angebotspreis, Nettoerlös, realisierten Gewinn und bis zu 200 aktuelle automatische Läufe je Depot. Detailpreise sind in Kupfer, Zeitangaben in UTC. Der Verlauf zählt Teilverkäufe als einzelne Buchungen. Noch ausstehende Bestätigungen und hypothetische Verkäufe aus der Vorschau sind ausgeschlossen.

### Updates ab v0.3.3

Von v0.3.2 und älter einmalig wie oben aktualisieren. Installiere die Anwendung unter `/Applications/GoblinQuant.app` oder `~/Applications/GoblinQuant.app`. Der Ordner muss für dein Benutzerkonto beschreibbar sein.

- **GQ → Check for Updates…** prüft die neueste stabile GitHub-Version. Zusätzlich prüft die laufende App beim Start und anschließend täglich. Bei einem Treffer zeigt die Menüleiste **GQ ↑** und im Menü erscheint **Install v…**.
- **Install & Restart** lädt das Update, prüft es und startet die App neu. **Later** verschiebt die Installation. Das Dashboard öffnet sich mit dem gespeicherten Port. Bei einem Update von einer Version vor v0.3.8 den alten Tab schließen.
- Die Datenbank bleibt unter `~/Library/Application Support/GoblinQuant/`. Vor dem Austausch entsteht dort eine SQLite-Sicherung namens `before-update.sqlite3`. Sie enthält auch die Testdepots. Bei Problemen helfen `market.log` und `update.log` in diesem Ordner.
- Kann die App nicht ersetzt werden, verschiebe sie in deinen persönlichen Ordner `~/Applications` und öffne sie erneut. Der Updater fordert keine Administratorrechte an. Für die automatischen Prüfungen reicht eine Verbindung zu GitHub. Es werden keine Handelsdaten übertragen.

### Simulation steuern und vergleichen

- **Pause all** stoppt die automatischen Buchungen. Der Import läuft weiter. Die Einstellung bleibt nach Neustart erhalten. **Start all** verarbeitet einen noch offenen frischen Stand sofort. Die Depotwahl steuert nur die Ansicht.
- **Strategy comparison** startet mit dem nächsten frischen, noch unverarbeiteten Marktstand. Adaptive, Adaptive V2, Adaptive V3, Waylaid Crates, Conservative und Optimistic erhalten jeweils 100g und 20g Reserve innerhalb dieses Betrags. Die Simulation läuft ohne Frist. Die Strategien können jederzeit ausgewertet werden.
- **Original portfolios** enthält die bisherigen beiden Depots samt Verlauf. Nur dort lässt sich bei pausierter Automatik über **Review simulation → Save simulation** eine manuelle Buchung bestätigen. Dabei werden auch ausgefilterte Vorschläge übernommen.
- **Item P&L** zeigt realisierte und offene Ergebnisse pro Einkauf. **History** zeigt bis zu 200 aktuelle automatische Läufe je Depot. Die Kurven zeigen das geschätzte Vermögen für die angezeigten Läufe. Ältere Daten bleiben lokal gespeichert. Fehlende Preise ergeben n/a. Die Haltedauer ist nach eingesetztem Kapital gewichtet.
- Adaptive nutzt bereits beim ersten Import sechs verfügbare Preise aus den vorigen acht Stunden des Marktüberblicks oder des Archivs. Nach 24 Stunden sinkt das Ziel bei Bedarf bis zum Einstand inklusive Gebühren. Nach 72 Stunden sind Verluste möglich. Ohne Umsatz bleibt Kapital gebunden. V2, V3 und Waylaid Crates übernehmen diese Verkaufsregeln. Bei den übrigen Strategien bleiben überfällige Positionen als **REVIEW** im Bestand.
- Beim Fortsetzen werden für bestehende Positionen auch beobachtete Verkaufsmöglichkeiten während der Pause innerhalb der 72 Stunden ausgewertet. Neue Käufe entstehen nur zum jüngsten frischen Stand. Die App erfindet keine fehlenden Stunden.

Zielsystem ist ein Mac mit Apple Silicon ab macOS 13. Lokale Entwicklungs-Builds sind ad hoc signiert. Releases ab 0.5.10 verwenden ein eigenes Zertifikat ohne Apple-Notarisierung. macOS kann den Start blockieren. Python, SQLite und die Oberfläche liegen im Paket. Docker, getrennte Datenbankdienste und Cloud-Konten sind nicht erforderlich.

Die App öffnet nur eine lokale Adresse auf 127.0.0.1 mit festem, konfigurierbarem Port. Der erste Abruf startet beim Öffnen, sofern das stündliche Limit es erlaubt. Nach Standby werden verpasste Stunden nicht einzeln abgerufen. Bei Problemen liegt das Log unter `~/Library/Application Support/GoblinQuant/market.log`. Zum Stoppen des Imports die App über das Menü beenden. Das Schließen des Browserfensters genügt dafür nicht.

- [Gesamtkonzept](CONCEPT.md) enthält alle fachlichen und technischen Entscheidungen.
- [Roadmap](ROADMAP.md) definiert überprüfbare Versionsziele.
- [Projektregeln](AGENTS.md) sichern die Übergabe zwischen Sessions.
- [Änderungen](CHANGELOG.md) dokumentieren veröffentlichte Stände.

## Entwicklung und Kommandozeile

Für die Kommandozeile und die Offline-Tests genügt Python ab 3.10 mit SQLite. Zum Erstellen des Mac-Pakets auf macOS mit Python 3.12 im Repo `bash build-mac.sh` ausführen. Auf Apple Silicon entsteht ein ARM64-Paket, auf Intel ein Universal-Paket mit ARM64- und Intel-Code. Für den Intel-Build müssen Python und alle nativen Abhängigkeiten beide Architekturen enthalten. Beide Varianten tragen für den stabilen Download-Link denselben ZIP-Namen. Das Skript baut in einer virtuellen Umgebung, prüft die Codesignatur und startet die gepackte App mit einer temporären Datenbank ohne Marktaufruf.

```sh
python3 -m unittest -v
python3 goblinquant.py sync
python3 goblinquant.py status
```

Der Befehl `sync` ruft einmalig [Auction House](https://auctionhouse.tk.gg/data/) ab. Die Mac-App führt diesen Schritt stündlich aus. Pro Datenbank wird höchstens ein Versuch pro Stunde zugelassen, auch nach Fehlern. Bitte denselben Markt nicht parallel aus mehreren Datenbanken abrufen. `status` arbeitet offline. Die Standarddatei liegt unter `~/Library/Application Support/GoblinQuant/market.sqlite3`.

Für einen vorhandenen JSON-Marktüberblick funktioniert auch der Offline-Import in eine Testdatenbank.

```sh
python3 goblinquant.py --db demo.sqlite3 import snapshot.json
python3 goblinquant.py --db demo.sqlite3 status
```

`imported` bedeutet gespeichert, `duplicate` bereits vorhanden und `rate_limited` auf den nächsten Abruf warten. `next_poll_utc` nennt den frühesten Zeitpunkt. `stale` kennzeichnet einen mindestens 90 Minuten alten Snapshot oder eine lokale Uhr vor der Quellzeit. `gaps` schätzt fehlende Stunden zwischen gespeicherten Snapshots. Die aktuelle Pause sieht man am Datenalter. Ein fehlerhafter Import endet mit Exitcode 1 und lässt vorhandene Kurse intakt.

Die Daten sind eine Übersicht je Item. Der günstigste Stückpreis gilt nicht automatisch für die gesamte gelistete Menge. Die Übersicht enthält weder alle Preisstufen noch verifizierte eigene Verkäufe. GoblinQuant führt keine Spielaktionen aus.

## Handel simulieren

Nach einem aktuellen Import zeigt die Vorschau alle passenden Positionen und fasst die Gründe für ausgeschlossene Angebote zusammen.

```sh
python3 goblinquant.py scan
python3 goblinquant.py paper
```

`scan` zeigt den möglichen Depotstand nach Auswertung der Folgedaten und eine Einkaufsliste. Alle Änderungen werden zurückgerollt. `paper` wertet ältere Positionen aus und bucht alle passenden neuen Vorschläge im lokalen Testdepot. Nach dem nächsten stündlichen `sync` erneut `paper` ausführen. Beim selben Snapshot entstehen keine doppelten Käufe. Der Befehl läuft einmalig. Für eine unabhängige optimistische Simulation beide Befehle mit `--optimistic` ausführen. Für einen Neustart der Simulation eine separate Datenbank mit `--db` wählen.

| Anzeige | Bedeutung |
|---|---|
| cash / available | Bargeld / nach Reserve einsetzbarer Betrag |
| tied / realized | Gebundener Einstand / bisheriger simulierter Gewinn aus Verkäufen |
| max / target | Kalkulierte Preisobergrenze und Verkaufsziel je Stück |
| potential | Möglicher Gewinn bei vollständigem Verkauf zum Zielpreis |
| HOLD / REVIEW | Weiter beobachten / nach 72 Stunden manuell prüfen |

Start mit 100g, 20g Reserve und höchstens 10g pro Item. Alle acht Portfolios simulieren 5 % Verkaufsgebühr und 24-Stunden-Auktionen. Cash enthält nur Bargeld. Die Anzeige darunter nennt die gebundene Kaution. Realized P&L enthält abgelaufene Kautionen. WAIT DEPOSIT bedeutet, dass der Händlerwert fehlt oder die Kaution aus dem freien Budget nicht finanzierbar ist. Bei jedem neuen Marktstand prüft die Simulation diese Positionen erneut. Altbestände starten ohne rückwirkende Verluste. Die Backtests behalten ihren einstellbaren Pauschalwert. Der Absatz ist geschätzt. Ein erreichter Angebotspreis belegt keinen Verkauf. Details stehen in [Abschnitt 4 des Konzepts](CONCEPT.md).

Datenbanken aus v0.2 bleiben erhalten. Für alte Zeilen fehlen die historischen Kennzahlen. Sie werden bei erneutem Import der ursprünglichen JSON-Datei ergänzt. Andernfalls genügt der nächste neue Snapshot. Vor einem Versionswechsel die geschlossene Datenbank sichern.


## Veröffentlichungen

Für eine neue Version zuerst die Änderungen testen und den Eintrag im Changelog vorbereiten. Anschließend die Datei `VERSION` auf die neue Nummer im Format `X.Y.Z` ohne v setzen. Beim Push dieser Änderung auf `main` startet der [Release-Workflow](.github/workflows/release.yml). Er baut eine Universal-App für Apple Silicon und Intel, prüft die ARM64-Architektur, führt Tests und eine Installation in einem temporären Verzeichnis aus und vergleicht die Version im App-Paket mit dem vorgesehenen Release. Erst danach erstellt er den Tag `vX.Y.Z` und veröffentlicht `GoblinQuant-arm64.zip` und `SHA256SUMS.txt`. Ein vorhandenes Release wird nicht überschrieben. Normale Codeänderungen lösen nur den Test-Build aus.

Für eine bestimmte Version lautet der Downloadpfad beispielsweise [v0.3.1](https://github.com/andre-fricke/goblin-quant/releases/download/v0.3.1/GoblinQuant-arm64.zip). Wer die Prüfsumme vergleichen möchte, lädt beide Dateien desselben Releases in ein Verzeichnis und führt dort `shasum -a 256 -c SHA256SUMS.txt` aus.
