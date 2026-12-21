# GoblinQuant · Roadmap

Stand 21.12.2026. v0.5.3 verwendet die API-Historie ab dem ersten Marktstand. Die Reihenfolge priorisiert ein früh nutzbares Ergebnis bei begrenztem Entwicklungsbudget.

## v0.5.3

- [x] Zwei neue Papierdepots, positiver erwarteter Ertrag nach Kaution, Gruppenlimit, täglicher und manueller Marktvergleich mit historischen Kautionen, Auswertung nach Gruppe und Kaufzeit sowie begrenzte Wiederholungen bei API-Fehlern.
- Lokal mit Python 3.12 geprüft. 132 Python-Tests und zwei Node-Tests bestanden, beide UI-Skripte syntaktisch geprüft. Testfälle umfassen Migration, Teilmengen, Rundung, Zeitgrenzen, Neustart und eine 23-Stunden-Lücke. Mac-Paket und Update prüft die Release-Pipeline. Forever-Referenz 1.60.1.71427 aus früherem Stand. Kein neuer Client-Build geprüft, Addon unverändert.
- Offen bleiben Genauigkeit der simulierten Verkäufe, Kautionsrundung im Client, unbekannte Gruppen, Laufzeit des täglichen Marktvergleichs auf dem M1 und Lücken bei Standby.

## Nächster Schritt

Den ersten gemeinsamen Marktvergleich prüfen und ab dem Start von V3 nach 24, 48 und 72 Stunden realisierte Gewinne, verlorene Kautionen und Restkosten gegenüber V2 vergleichen. Crates wegen der 20g-Grenze zusätzlich je gebundenem Gold auswerten. Weiterhin nur Papierhandel.

V2-Start, Zahl der geeigneten Archivartikel und ersten Tagesabschluss prüfen. Nach 24, 48 und 72 Stunden gemeinsame Zeiträume vergleichen. Fallzahlen, offene Ware und Kautionsverluste berücksichtigen. Keine automatische Übernahme von V2 ins Spiel.

Im Forever-Client die Rundung bei Teilverkäufen prüfen und den Anteil wartender Positionen im Bericht beobachten. Auf dem Mac den automatischen Backfill, die erste ETA-Auswertung und das Speicherwachstum messen. Adaptive zunächst weiter gegen Conservative und Optimistic simulieren. Das persönliche Testfenster ist keine technische Frist. Danach Schwellen auf getrennten Zeitabschnitten prüfen. Die Wirkung von Events und die Schätzung der Abverkaufsdauer brauchen unabhängige Beobachtungen. Vor ML zunächst Fehlerraten, Selektion und zeitliche Validierung prüfen.

## Versionen und Abnahmekriterien

- [x] **v0.1.0 – Konzept.** Gesamtumfang, Quellenprüfung, offene technische Fragen, Übergaberegeln und Rollen der Komponenten dokumentiert.
- [x] **v0.1.1 – Lokaler Betrieb.** Eine eigenständige macOS-App mit SQLite und separatem WoW-Addon als Ziel festgelegt.
- [x] **v0.2.0 – Lokaler Import.** Einen Snapshot mit Python in SQLite speichern. Nach Neustart und simulierter sechsstündiger Pause Datenalter prüfen und fehlende Stunden markieren. Zweiter Import erzeugt keine Duplikate. Falscher Markt, Lücken und alte Daten sind erkennbar.
- [x] **v0.3.0 – Erste nutzbare Analyse.** Mit 100g Budget, 20g Reserve und 10g Itemlimit eine begründete Einkaufsliste oder Gründe für fehlende Treffer anzeigen. Paper Trading mit späteren Preisen auswerten. Kein Addon erforderlich.
- [x] **v0.3.1 – macOS-Paket.** Auf Apple Silicon ohne separat installiertes Python, Docker oder Datenbankserver starten. Menüleiste, Login-Start, lokales Dashboard, stündlichen Import, Standby und Update mit Datenerhalt testen.
- [x] **v0.3.2 – Automatisches Paper Trading.** Neustart, Pause, Altbestand, atomare Buchungen, doppelte Snapshots und eine simulierte Woche geprüft. Vergleich und History im Browser getestet.
- [x] **v0.3.3 – In-App-Update.** Versionsprüfung, bestätigter Download, Prüfung vor Installation, Datensicherung und atomarer Austausch.
- [x] **v0.3.4 – Copy Report.** 43 lokale Tests bestanden. Browserkopie und manuelle Ersatzansicht im Chromium-Test geprüft. Physische Mac-Zwischenablage noch offen.
- [x] **v0.3.5 – Wochenvergleich.** 50 lokale Tests unter Linux bestanden. Chromium mit 169 synthetischen Ständen, Depotwechsel, Pause und Bericht geprüft. Mac-Paket im Release-Workflow prüfen. Keine Prüfung am Spielclient. Umsatz und Preisstufen bleiben Schätzungen.
- [x] **v0.3.6 – Fortlaufender Vergleich.** 50 lokale Tests bestanden. Chromium mit 221 synthetischen Ständen und allen fünf Depots geprüft. Keine Änderung der Handelsregeln oder Spielanbindung.
- [x] **v0.3.7 – Keep Mac Awake.** 55 lokale Tests bestanden. Stromwechsel und Fehler simuliert. Pakettest für IOKit und Menü ergänzt. Physischer Wechsel zwischen Akku und Netzteil sowie Langzeitbetrieb auf dem M1 bleiben vor Ort zu prüfen.
- [x] **v0.3.8 – Dashboard Port.** 59 lokale Tests bestanden. Neustart mit Standardport, Portkonflikte, Wechsel und Origin-Prüfung lokal getestet. Manueller Menütest auf dem persönlichen Mac bleibt offen.
- [x] **v0.3.9 – Marktanalyse und Backtesting.** 67 lokale Tests bestanden. Vergleich mit fortlaufenden Buchungen für jeden Testzeitpunkt, unveränderte Quelldaten, Datenlücken und verspätete Importe geprüft. Chromium mit synthetischen Preisen auf Desktop- und Handybreite geprüft. Tatsächlicher Absatz bleibt unbekannt.
- [x] **v0.4.0 – Lesender Preisabgleich.** Separates Addon, manueller Export, Limit je Preisstufe, Schutz bei Änderungen und unvollständigen Ergebnissen. 72 Python-Tests, Chromium und Lua 5.1 mit simulierten Ereignissen bestanden. Recherche zu 1.60.1.71427, Interface 16001. Einzelprüfung am 15.12.2026 auf Build 1.60.1.71427, Interface 16001 per Nutzer-Screenshot bestätigt.
- [x] **v0.4.1 – Listenabgleich.** 74 Python-Tests und Lua-5.1-Prüfung mit simulierten Preisstufen, Goldwechsel und Zeitüberschreitung bestanden. Browserexport für Einzelitem und Liste getestet. Mehrfachabfragen, Tooltips und Darstellung im Spiel noch offen.
- [x] **v0.4.2 – Budgetvergleich.** Elf Abfragen in v0.4.1 auf dem Forever-Client per Screenshot bestätigt. 77 Python-Tests, Chromium für Listenexport und Lua 5.1 mit simulierten Preisstufen, Limits, Ausschlüssen und Budgetwechseln bestanden. Neue Darstellung und gespeicherte Einstellungen müssen noch im Spiel geprüft werden.
- [x] **Machbarkeitsprüfung Datenaustausch.** Quellen und Ablauf GQ3 geprüft. Lua-5.1-Test für frische und 85 Minuten alte Daten. Listenlauf 24/24 im Nutzer-Screenshot. Keine neue App-Version.
- [x] **v0.4.3 – Datenaustausch.** 82 Python-Tests und Lua 5.1 mit simuliertem Build 1.60.1.71427, Interface 16001. Doppelte Ereignisse, falscher Realm, neutrale Zone, alte Referenzen, Scanimport, privates Uploadziel und unveränderte Daten geprüft. Private README über GitHub geschrieben und gelesen.
- [x] **v0.4.4 – Leerer Realmname.** 82 Python-Tests und Lua 5.1 mit simuliertem Forever-Build 1.60.1.71427 bestanden. Leere Namen, ID-Wechsel, spät verfügbare Namen, Charakterwechsel und fehlende Identität geprüft. Simulation aus dem privaten Repo gelesen.
- [x] **v0.4.5 – Automatischer Start.** Charakterbindung und Laden der Liste unter v0.4.4 im Screenshot bestätigt. Verzögertes Text-Ereignis im Lua-5.1-Test für Build 1.60.1.71427 simuliert. Abbruch vor dem Fix reproduziert. Erststart, erneutes Öffnen und manueller Import nach der Änderung geprüft. 82 Python-Tests.
- [x] **v0.4.6 – API-Historie und revisionsfähige Simulation.** Automatischer Lauf 24/24 mit einem Timeout und privater Export in v0.4.5 bestätigt. 96 Python-Tests und Lua 5.1 mit simuliertem Forever-Build 1.60.1.71427. Echter Überblick und Small Egg mit 714 Detailstunden sowie 32 Tageskerzen, Browserprüfung von Suche, Nachladeauftrag und Item-Replay. Migration einer v0.4.5-Testdatenbank mit 52 Positionen ohne Änderung der vorhandenen Tabelleninhalte. Live-Abnahme der Timeout-Wiederholung im Client offen.
- [x] **v0.4.7 – 24-Stunden-Kautionen.** Alle fünf laufenden Portfolios, 103 Python-Tests, Chromium und Migration einer v0.4.6-Testkopie mit 55 Positionen geprüft. Referenzbuild 1.60.1.71427 (16001). Keine Addon-Änderung. Live-Bestätigung der anteiligen Erstattung offen.
- [ ] **Ingame-Abnahme vor Handelsfunktionen.** Tatsächlichen Build und Markt prüfen, vollständige Stufen, Eigenangebote, Wartezeiten und Preisänderungen am AH abgleichen. Nur bestätigte spätere Ausführungen verbuchen.
- [x] **0.5.0 – Auswertung und Qualität.** 113 Python- und zwei Node-Tests, lokale HTTP-Abfragen und vier simulierte Tage mit Lücken und doppelten Aufrufen. Alle 92 Positionen des Vergleichs vom 16.12. um 21:03 UTC reproduzieren die drei bisherigen Depotwerte. Gedeckelt 102,7534 / 103,8339 / 120,6351 Gold in der Reihenfolge Adaptive, Conservative, Optimistic. Freigabe über den geprüften Mac-Build. Referenz bleibt Forever 1.60.1.71427 aus 0.4.7, aktuell kein Client geprüft.
- [x] **0.5.1 – Bericht und Kapitalbindung.** 119 Python- und zwei Node-Tests. Teilverkäufe, Datenpausen, negative Erträge, spätes Replay und fehlerhafte Archive geprüft. Referenzbuild 1.60.1.71427, keine Client- oder Addon-Änderung. Nächster Schritt ist der Abgleich der ersten fälligen Kautionen und des nächsten Detailfehlers im privaten Export. Der historische ValueError lässt sich ohne ursprüngliche Antwort nicht auflösen.

- [x] **0.5.2 – Adaptive V2 und Archivtests.** Eigene 100g ab dem nächsten Marktstand, Kalibrierung anhand früherer Adaptive-Käufe, Mengenbegrenzung und Ereignisrisiken. Fortschritt der täglichen Einzeltests bleibt bei Unterbrechungen erhalten. 124 Python- und zwei JavaScript-Tests sowie Mac-Build mit Start- und Updateprüfung erfolgreich. Kein neuer Forever-Client geprüft, Referenz bleibt 1.60.1.71427. Offene Risiken sind kleine Stichproben, Selektionsverzerrung im Archiv, Laufzeit auf dem M1 und der Unterschied zwischen modellierten Verkäufen und echten Geboten.
- [ ] **Abnahme 0.5.0.** Auf macOS Dashboard und Paket testen, ersten konkreten API-Fehler prüfen, Replayspeicher und Laufzeit messen. Frühere ValueError-Ursache ohne Antwortdaten offen. Nach 72 Stunden Verkaufshäufigkeiten und Kautionsverluste überprüfen. Adaptive-Ranking verwendet weiterhin die bisherige Heuristik. Optimistic bleibt eine Modellobergrenze mit Vollfüllungen am Ziel.
- [ ] **Später – Action Center und Sell Queue.** Manuelle Postabholung, Teilmengen, private Bestände, HOLD, SELL, REVIEW, abgebrochene Queue und Rückläufer prüfen.
- [ ] **v1.0.0 – Wiederverkauf.** Auf dem Mac vom Import bis zum verbuchten Verkauf durchspielen. Beispielrechnung aus dem Konzept, Neustart und doppelte Ereignisse testen. Addon-Installation, Wiederherstellung und Ressourcenverbrauch prüfen. Installationsanleitung abschließen.
- [ ] **v1.1.0 – Berufe.** Charaktere, Rang, exakter Skill, Aktivschalter und Rezeptkenntnis speichern. Unbekannte Werte und manuelle Korrekturen erhalten.
- [ ] **v1.2.0 – Verarbeitung.** Alchemy, Disenchanting und Tailoring mit direktem Verkauf vergleichen. Fehlendes Rezept und unsichere Ausbeute testen.
- [ ] **v1.3.0 – Produktionsketten.** Weitere Berufe, Transfers und mehrstufige Verarbeitung ohne doppelte Materialzuweisung prüfen.
- [ ] **v1.4.0 – Dashboard und Push.** Auswertungen gegen Handelsbuch abgleichen. Veraltete oder doppelte Benachrichtigungen unterdrücken.
- [ ] **v1.5.0 – Erweiterte Validierung der Backtests.** Zeitlich getrennte Testdaten verwenden. Prognosefehler, unverkaufte Ware und realisierte Gewinne separat ausweisen.
- [ ] **Optionale spätere Cloud-Migration bei Bedarf.** Wiederherstellung aus lokalem Backup, geschützte Verbindung und unabhängigen Betrieb bei ausgeschaltetem Mac prüfen.

## Auslieferung

[v0.3.2 Universal-Build](https://github.com/andre-fricke/goblin-quant/actions/runs/49413354019) auf macOS 15.8.3 mit Intel-Prozessor. Alle 31 Tests, ARM64-Prüfung der Mach-O-Dateien, Signaturprüfung und Starttest auf Intel bestanden. Der lokale Browsertest deckt die Übernahme eines simulierten Bestands, die zweite Strategie, den Vergleich, den Verlauf und die gespeicherte Pause ab. Mit dem Marktstand vom 14.12.2026 um 23:04 MEZ wurden je neuem Testdepot neun Positionen für 79g 99s 53c eröffnet. Diese Testwerte sind keine Verkaufsprognose.

[v0.3.1](https://github.com/andre-fricke/goblin-quant/releases/tag/v0.3.1) ist als öffentliche Apple-Silicon-ZIP veröffentlicht. Download ohne Anmeldung, Archivintegrität, SHA-256 und Paketversion geprüft. Beim Test der nächsten Release-Prüfung wurde die korrekte Version akzeptiert und eine abweichende oder ungültige Version abgelehnt.

## Offene Prüfungen

Am 14.12.2026 unter Linux mit Python 3.12 getestet. Ein Live-Snapshot von 21:04:33 UTC ergab 7.409 Items, 417.658 Auktionen und 4.145.059 Einheiten. 37 Items hatten keine aktiven Angebote. Zweiter Import als Duplikat erkannt. SQLite-Integrität und Fremdschlüssel ohne Befund. Acht Offline-Tests bestanden. Bei sechs Stunden zwischen zwei Snapshots fehlen fünf Zwischenstände.

v0.3.0 unter Linux mit Python 3.12 geprüft. 19 Offline-Tests bestanden. Der gespeicherte Snapshot von 21:04:33 UTC ergab acht simulierte Käufe für 79g 56s 93c, 20g 43s 07c Restbestand und keine weiteren Käufe bei Wiederholung. Die Verkaufsszenarien wurden mit synthetischen Folgedaten getestet. Die Vorhersagequalität ist noch offen.

v0.3.1 im [Build 49406968204](https://github.com/andre-fricke/goblin-quant/actions/runs/49406968204) auf macOS 26.7.3 arm64 geprüft. Alle 25 Tests bestanden. Ad-hoc-Signatur verifiziert und das gebaute Paket mit temporärer Datenbank, Menüinitialisierung, Webressourcen und Portfolio-API gestartet. Im lokalen Chromium-Test wurden Vorschau, Suchfilter, beide Szenarien, Abbruch, Bestätigung und leere oder veraltete Daten geprüft. Standby und Neustart wurden mit simulierter Zeit und erneuter Datenbanköffnung getestet.

Offen bleiben der tatsächliche Login-Start, physischer Standby, manuelles Update mit bestehender Datenbank, Live-Netzabruf im Mac-Paket, Langzeitmessungen, ältere macOS-Versionen und der englische WoW-Client. Es liegt keine Developer-ID-Signatur oder Apple-Notarisierung vor. Der Live-Abruf erfolgte per HTTPS mit curl und der Import über die JSON-Datei. Die Abrufregeln des Datenanbieters und die Clientgrenzen aus Abschnitt 8 des Konzepts vor dem jeweiligen Schritt erneut prüfen.
