# Changelog

## Release-Prozess

- Änderungen an VERSION auf main bauen und veröffentlichen die geprüfte App über GitHub Releases. Dashboard, HTTP-Kennung und App-Paket übernehmen die Versionsnummer aus derselben Datei.

## v0.5.16 · 01.01.2027

- Positionsfenster im AH und am Briefkasten für bis zu sechs verschiedene Artikel. Neue Positionen laufen über Track, Select, Watch und Confirm. Käufe, Abholungen und Einstellungen bleiben manuell.
- Gemeinsamer Einstellhinweis für Positionsfenster und unterstützte Item-Tooltips. Die erste Regel empfiehlt sofortiges Einstellen nach frischer Preisprüfung oder eine spätere Prüfung.
- Bestätigte Erlöse bleiben im bisherigen Handelsbuch. Unklare Mengen und Belege führen zu keiner Gutschrift. Die neue Bedienung ist bislang offline getestet.

## v0.5.15 · 30.12.2026

- Das Handelsbuch zeigt gezahlte, erstattete und verlorene Kaution getrennt an. Bei vollständigem Verkauf darf die Erstattung geringer ausfallen. Die Gebühr muss mit dem Anhang übereinstimmen.
- Noch offene, verifizierte Auktionen aus 0.5.14 lassen sich mit der vorhandenen Verkaufspost erneut prüfen. Keine automatische Buchung und kein Aufheben bestehender Sperren.
- Regressionstest mit 348c Verkauf, 2c gezahlter Kaution, 1c Erstattung, 17c Gebühr und 332c Auszahlung. Bei 240c Einkauf bleiben 90c Gewinn.

## v0.5.14 · 26.12.2026

- Die private Synchronisierung greift über die integrierte Komponente GoblinQuantKeychain auf den bisherigen Schlüsselbundeintrag zu. Beim Wechsel kann eine letzte Freigabe erforderlich sein.
- Der Mac-Build prüft zwei unterschiedlich signierte Programmstände derselben Identität, einen abgewiesenen Fremdaufruf und Lesen, Ändern und Entfernen eines Testeintrags ohne Dialog.
- Handel, Addon-Funktionen und Simulationen bleiben unverändert.

## v0.5.13 · 26.12.2026

- Lokales Handelsbuch je Charakter für manuell bestätigte Verkäufe eines kompletten Testloses. Anzeige mit `/gq ledger`.
- Mehrere Verkaufsbelege, abweichende Beträge und unklare Zuordnung bleiben offen. Erneute Bestätigung derselben Auktionsnummer ändert die Bilanz nicht.
- Keine rückwirkenden Buchungen. Nach der Synchronisierung WoW vollständig neu starten.

## v0.5.12 · 22.12.2026

- Die Mac-Synchronisierung und der Dashboard-Download liefern die Diagnose im Hauptaddon aus. Einmalig WoW nach der Installation vollständig neu starten.
- `/gq probe` zeigt die Befehle. Die Diagnose speichert Berichte und Testlos pro Charakter getrennt von Watchlist, Simulation und alten Probe-Daten.
- Die eigenständige Probe wird weder aktualisiert noch entfernt. Sie kann deaktiviert werden.

## v0.5.11 · 21.12.2026

- AH-Status in Menüleiste und Trading ergänzt. Das Addon erkennt leere und ausstehende Listen getrennt.
- Unabhängige V2- und V3-Vergleiche mit zwei festen Wochen, täglichen Zwischenständen und separatem Test ohne die größte Warengruppe ergänzt.
- Handelsregeln und laufende Depots bleiben unverändert.

## v0.5.10 · 21.12.2026

- Dauerhafte Signaturidentität für den Schlüsselbund vorbereitet. Ohne eingerichtetes Signatur-Secret pausiert die Veröffentlichung. Beim ersten Wechsel kann eine neue Freigabe nötig sein.
- Der Updater prüft bei signierten Installationen die Bindung an das bisherige Zertifikat. Entwicklungs- und Testschlüssel werden nicht für Releases verwendet.

## v0.5.9 · 21.12.2026

- Optionalen AH-Abgleich für gespeicherte Adaptive-V3-Käufe hinzugefügt. Die allgemeine Liste bleibt voreingestellt.
- Addon und Mac-App verbinden die manuelle oder automatische Prüfung über die Entscheidungsnummer. Der letzte V3-Scan ist mit Build, Budgetmodus und Ergebnis je Artikel im Dashboard einsehbar.
- Keine Kaufaktionen oder Änderungen der Handelsregeln. Für V3 wird das aktualisierte Addon benötigt.

## v0.5.8 · 21.12.2026

- Trading, Simulation, Research und Settings getrennt. Depot und Positionen erscheinen vor den Detailanalysen.
- Kompakte Vergleichstabelle und aufklappbare Auswertungen ergänzt. Die allgemeine AH-Prüfliste ist unabhängig von der Depotwahl gekennzeichnet.
- Keine Änderung an Strategien, Datenformaten oder Addon.

## v0.5.7 · 21.12.2026

- Conservative-Ergebnisse nach Item und Tag mit Kaufentscheidungen von Adaptive, V2 und V3 bei gleichen Besuchszeiten verglichen.
- Getrennte Simulationen ohne die drei stärksten positiven Artikel und mit halbierter Verkaufskapazität hinzugefügt.
- Automatischen Vergleich der festgelegten Besuchszeiten über die folgenden sieben Tage mit zwei Referenzplänen eingerichtet. Dashboard und privater Bericht zeigen den jeweils erreichten Stichtag.

## v0.5.6 · 21.12.2026

- Tagesvergleiche aus 0.5.4 ohne gespeicherten Berechnungszeitpunkt werden vor der Uhrzeitensuche einmal erneuert. So bleiben Vergleich und Suche auch nach weiteren Marktimporten im selben Zeitfenster.

## v0.5.5 · 21.12.2026

- Automatischer Vergleich aller 2.324 Kombinationen aus einer bis drei vollen Besuchsstunden pro Tag und Strategie mit lokaler Fortsetzung und Gegenprüfung am ausführlichen Replay.
- Historische Bestzeiten, Gleichstände, verpasste Termine und Zusatznutzen eines weiteren Besuchs im Dashboard und im privaten Bericht.
- Bis zu drei frei wählbare Termine für den manuellen Marktvergleich.

## v0.5.4 · 21.12.2026

- Täglicher Backtest für einen und zwei AH-Besuche neben dem bisherigen Vergleich je Marktstand. Übersicht im Dashboard und im privaten Simulationsbericht.
- Frei wählbare Berliner Stunden im manuellen Marktvergleich mit historischen Kautionen. Fehlende frische Daten führen zu verpassten Terminen.
- Verkäufe laufen bei aktiven Angeboten offline weiter. Käufe, Preisänderungen und erneute Postings sind im Sitzungstest nur zur Besuchszeit möglich.

## v0.5.3 · 21.12.2026

- Adaptive V3 und Waylaid Crates als getrennte Experimente mit Kautionsrisiko vor dem Kauf und Gruppenlimit hinzugefügt. Bestehende Depots laufen weiter.
- Gemeinsamen Markt-Backtest mit historischen Kautionen ergänzt, täglich automatisch und manuell. Einzelstudien mit pauschalen Kosten bleiben separat.
- Ergebnis nach Warengruppe und Kaufzeit in Dashboard und privatem Simulationsbericht ergänzt.
- Überlange Stundenreihen auf den Abrufzeitraum begrenzt und erneute Abrufe nach vorübergehenden Verbindungsfehlern innerhalb der bestehenden Quote priorisiert.

## v0.5.2 · 17.12.2026

- Adaptive V2 als viertes Vergleichsdepot mit eigenem Start. Die beiden ursprünglichen Depots und alle bisherigen Vergleichsdaten bleiben erhalten.
- Verkaufsprognosen aus historischen Adaptive-Ergebnissen, kürzere geplante Bindung und kleinere Mengen bei Eventrisiko und Preisspitzen.
- Fortsetzbare Sieben-Tage-Tests aller geeigneten archivierten Artikel, Übersicht im Dashboard und im privaten Bericht. Keine zusätzlichen API-Aufrufe.

## v0.5.1 · 16.12.2026

- Vergleichskarten und Bericht zeigen realisierten Ertrag pro Goldstunde, Restkapital nach Alter und Positionen ohne Teilverkauf.
- Adaptive vergleicht ETA und simulierte Verkaufsdauer. Der Bericht nennt die größten Kapitalbindungen ab 24 Stunden und die längsten Überschreitungen.
- Private Synchronisation übernimmt automatische Studien auch nach dem ersten Export. Detailfehler bleiben nach späteren erfolgreichen Abrufen sichtbar. Keine Änderung der Handelsregeln.

## v0.5.0 · 16.12.2026

- Gedeckelter Bestandswert, Händlerverkauf, Preisspitzen und Ereignisvergleich für offene Bestände. Separate Verkaufsquoten nach 24, 48 und 72 Stunden.
- Automatischer lokaler Item-Rückblick und zeitgerechte Archivdaten im Markt-Backtest. Mengenabhängige Abverkaufsanalyse mit Volumenaufteilung und Handelshoch.
- Detailfehler zeigen Item und Prüfgrund. Leere Angebotsstunden mit null Bestand sind zulässig. Keine Änderung der Handelsregeln, der alten Kurven oder des Addons.

## v0.4.7 · 15.12.2026

- Paper Trading bindet 24-Stunden-Kautionen, erstattet sie bei simulierten Verkäufen und zieht verfallene Beträge vom Ergebnis ab. Der Bericht weist beide Beträge pro Depot und Position aus.
- Bestehende Portfolios, Entscheidungen und Kurven bleiben erhalten. Ab dem nächsten frischen Durchlauf gilt das neue Modell. Keine rückwirkenden Verluste.
- Die 20g-Reserve bleibt geschützt. WAIT DEPOSIT markiert Positionen ohne finanzierbare Kaution oder ohne Händlerwert. Backtest und Addon bleiben unverändert.

## v0.4.6 · 15.12.2026

- Adaptive startet mit der 24-Stunden-Reihe im Marktüberblick. Priorisierte Itemhistorien, Tageskerzen, dauerhafte SQLite-Ablage und automatisches Nachladen. Keine Wartefrist.
- **Market analysis → Request 30 days** und **Backtest this item** für gezielte Einzelanalysen. Getrennter Marktvergleich, einstellbare Depositverluste und lokale Entscheidungsprotokolle.
- Portfolioverlauf bleibt erhalten. Neue Strategieversion mit Liquidität, Kalender, Kapitalbindung und ETA-Auswertung. Keine echten Käufe.
- AH-Abfragen bekommen bei Timeout einen zweiten Versuch. Itemnamen und Live-Abweichungen im privaten Bericht. Bei verbundener App das Addon beim nächsten Login oder Reload laden.

## v0.4.5 · 15.12.2026

- **Automatic watchlist** ersetzt beim automatischen Start das manuelle Eingabefeld. Ein verzögertes Text-Ereignis kann den Scan nicht mehr löschen. Der manuelle Import bleibt über `/gq` erreichbar.

## v0.4.4 · 15.12.2026

- `/gq auto` unterstützt einen leeren Realmnamen über die Realm-ID oder eine lokale Charakterbindung. Genauere Fehlermeldungen für Region, Fraktion, Stadt, AH-Fenster und Identität. Nach dem App-Update bei verbundenem WoW-Ordner auf **Watchlist ready** warten und im laufenden Spiel einmal `/reload` ausführen.

## v0.4.3 · 15.12.2026

- **Connect WoW Forever…** installiert das Addon und pflegt die Beobachtungsliste. Einmalig am EU-PvP-Horde-AH mit `/gq auto` aktivieren. Nur Preisabfragen. Ab 90 Minuten nur Livepreise.
- **GitHub Sync…** überträgt optional Simulation und gespeicherte AH-Prüfungen getrennt in das private Daten-Repo. [Einrichtung](README.md#automatischer-preisabgleich-und-privater-export-ab-v043).

## v0.4.2 · 15.12.2026

- **Copy AH list** kopiert bis zu 24 Kandidaten direkt aus dem Dashboard. Neues GQ3-Format. Das separate Addon aus **In-game check** erneut installieren.
- Virtuelle Budgets von 10g bis 500g und Charaktergold mit denselben Preisstufen vergleichen. Reserve, Limits, Mindest-ROI und Gebühren sind konfigurierbar. Einzelne Items per Checkbox ausschließen.
- Verteilung nach Nettorendite, Risiko und geschätztem Absatz. Anzeige von Snapshot, Livepreis, Ziel und geschätzter Verkaufsdauer. Kein Goldeinsatz.

## v0.4.1 · 15.12.2026

- **In-game check** exportiert eine ganze Liste oder ein einzelnes Item. Das separate Addon erneut herunterladen und ersetzen.
- **Check list** prüft Preisstufen nacheinander und berücksichtigt das verfügbare Charaktergold. Tabelle mit Namen, Icons, Tooltips, bezahlbaren Mengen und geschätztem Nettogewinn samt ROI. Weiterhin ausschließlich lesender Zugriff.

## v0.4.0 · 15.12.2026

- **In-game check** bietet den Download des separaten WoW-Forever-Addons und kurzlebige Prüfcodes für je eine Commodity.
- **/gq** prüft am geöffneten AH die angebotenen Mengen und Preise. **/gq info** zeigt Clientinformationen. Erste Testversion ohne Kauf, Gebot oder Posting. Live-Abnahme steht aus.

## v0.3.9 · 15.12.2026

- **Market analysis** zeigt interaktive Preiskurven, Preisrisiko, geschätzte Liquidität und Verkaufsdauer sowie historische Tageszeiten pro Item. Offene Lose ab 24 Stunden werden hervorgehoben.
- **Backtest strategies** vergleicht Adaptive, Conservative und Optimistic über gespeicherte Marktstände mit einstellbarer Mindest-ROI. Der Test läuft isoliert und zeigt realisierte und offene Ergebnisse getrennt.

## v0.3.8 · 15.12.2026

- Das Dashboard bleibt unter http://127.0.0.1:50701/ erreichbar. **GQ → Dashboard Port…** ändert den Port im laufenden Betrieb und speichert ihn für künftige Starts. **Use Default** stellt die Standardadresse wieder her.
- Portkonflikte lassen sich ohne Neustart beheben. Die Simulation läuft im Hintergrund weiter.

## v0.3.7 · 15.12.2026

- **GQ → Keep Mac Awake** verhindert auf Wunsch den automatischen Ruhezustand am Netzteil. Display und Bildschirmsperre bleiben unabhängig. Die App merkt sich die Auswahl und zeigt den aktuellen Status an.

## v0.3.6 · 15.12.2026

- Fortlaufender Strategievergleich ohne Wochenziel, Countdown oder festen Auswertungszeitpunkt. Alle fünf Depots behalten ihre Buchungen.
- Dashboard und Bericht zeigen bis zu 200 aktuelle Läufe je Depot. Die Handelsregeln bleiben unverändert.

## v0.3.5 · 15.12.2026

- Drei neue Vergleichsdepots mit gemeinsamem Start, mindestens 168 abgedeckten Stunden und gespeichertem Zwischenstand. Beide bisherigen Depots bleiben erhalten.
- Adaptive prüft Preisverlauf, Schwankungen und Umsatz. Verkaufsziele passen sich nach 24 und 72 Stunden an.
- Dashboard und Copy Report zeigen geschätztes Vermögen, offene Ergebnisse, Abverkauf und Kapitalbindung. Weitere Details in Item P&L. Ausschließlich Simulation.

## v0.3.4 · 15.12.2026

- **Copy Report** im GQ-Menü und im Dashboard kopiert beide Testdepots samt Verkaufsergebnissen, Beständen, Datenlücken und Verlauf.
- Bei blockierter Zwischenablage zeigt das Dashboard den Bericht zum manuellen Kopieren an.

## v0.3.3 · 15.12.2026

- **GQ → Check for Updates…**, tägliche Versionsprüfung und Installation nach Bestätigung.
- Prüfsumme, Paketkennung, Signatur und Probestart vor dem Austausch. SQLite-Sicherung und Wiederherstellung der vorherigen App bei frühem Startfehler.
- Universal-Build mit zusätzlichem Installationstest. Für v0.3.2 und ältere Versionen ist noch ein manuelles Update nötig.

## v0.3.2 · 14.12.2026

- Automatische Simulation für beide Depots beim Start und nach jedem frischen Marktimport. Bestehende Positionen bleiben erhalten.
- Gemeinsame Pause, gespeicherter Modus, Vergleich beider Depots und Verlauf der letzten 168 Durchläufe.
- Ausfallsichere gemeinsame Buchung mit Schutz vor doppelter Verarbeitung. Keine Aktionen im Spiel.

## v0.3.1 · 14.12.2026

- Eigenständige Apple-Silicon-App mit GQ-Menü, optionalem Login-Start und stündlichem Import.
- Lokales englisches Dashboard mit zwei Testdepots, Suchfilter, Positionsübersicht, Ausschlussgründen und bestätigter Stapelbuchung.
- Geänderte Vorschläge werden vor dem Speichern abgewiesen. Keine Spielaktionen.
- [Öffentlicher Download und SHA-256-Prüfsumme](https://github.com/andre-fricke/goblin-quant/releases/tag/v0.3.1) aus dem verifizierten Original-Build.
- [Mac-Build](https://github.com/andre-fricke/goblin-quant/actions/runs/49406968204) mit 25 Tests, Codesignaturprüfung und Starttest der gepackten App.

## v0.3.0 · 14.12.2026

- Vorschau mit Preisobergrenze, Menge, Zielpreis, geschätztem Gewinn, ROI und Ausschlussgründen.
- Zwei getrennte SQLite-Testdepots mit 100g Startkapital, Teilverkäufen und Prüfung nach 72 Stunden.
- Historische Kennzahlen aus dem Marktüberblick. Bestehende Datenbanken können die ursprüngliche JSON-Datei erneut einlesen.
- 19 Offline-Tests und Simulationslauf mit einem echten Marktüberblick.

## v0.2.0 · 14.12.2026

- Einmaliger Marktimport für EU PvP Horde, JSON-Import und lokale Statusanzeige.
- SQLite mit atomaren Schreibvorgängen, Duplikatschutz und einstündiger Abrufsperre.
- Erkennung von Datenlücken und veralteten Preisen. Acht Offline-Tests und ein echter Marktüberblick geprüft.
- Noch keine macOS-Paketierung, Hintergrundplanung oder Handelsvorschläge.

## v0.1.1 · 14.12.2026

- Lokale Architektur auf eine macOS-App mit integrierter Python-Laufzeit, SQLite und separatem Lua-Addon umgestellt.
- Wiederaufnahme nach Ausfällen, Ressourcenmessung und Paketierung in die Planung aufgenommen. Cloud-Migration bleibt optional.
- Ausschließlich Dokumentation.

## v0.1.0 · 14.12.2026

- Gesamtkonzept für WoW Forever EU PvP Horde, englischer Client.
- Lokaler Start mit 100g, konfigurierbare Berufe, geplanter Cloud-Umzug.
- Handelsablauf, Schutzregeln, Datenquellen und Abnahmekriterien dokumentiert.
- Reiner Dokumentationsstand ohne ausführbaren Code.
