# GoblinQuant · Roadmap

Stand 14.12.2026. Nur die Planung ist abgeschlossen. Die Reihenfolge priorisiert ein früh nutzbares Ergebnis bei begrenztem Entwicklungsbudget.

## Nächster Schritt

Nach Freigabe der Implementierung mit v0.2.0 beginnen. Zuerst einen einzigen Snapshot für EU PvP Horde auf Marktkennung, Zeitstempel, Preisbasis und Mengen prüfen. Bei unklaren Einheiten den Import stoppen. Danach den bestätigten Datensatz als kleine reproduzierbare Testgrundlage nachbilden.

## Versionen und Abnahmekriterien

- [x] **v0.1.0 – Konzept.** Gesamtumfang, Quellenprüfung, offene technische Fragen, Übergaberegeln und Rollen der Komponenten dokumentiert.
- [x] **v0.1.1 – Lokaler Betrieb.** Eine eigenständige macOS-App mit SQLite und separatem WoW-Addon als Ziel festgelegt.
- [ ] **v0.2.0 – Lokaler Import.** Einen Snapshot mit Python in SQLite speichern. Nach Neustart und simulierter sechsstündiger Pause Datenalter prüfen und fehlende Stunden markieren. Zweiter Import erzeugt keine Duplikate. Falscher Markt, Lücken und alte Daten sind erkennbar.
- [ ] **v0.3.0 – Erste nutzbare Analyse.** Mit 100g Budget, 20g Reserve und 10g Itemlimit eine begründete Einkaufsliste oder Gründe für fehlende Treffer anzeigen. Paper Trading mit späteren Preisen auswerten. Kein Addon erforderlich.
- [ ] **v0.3.1 – macOS-Paket.** Auf Apple Silicon ohne separat installiertes Python, Docker oder Datenbankserver starten. Menüleiste, Login-Start, lokales Dashboard, stündlichen Import, Standby und Update mit Datenerhalt testen.
- [ ] **v0.4.0 – Ingame-Prüfung.** Build und Schnittstellen prüfen. Eine Empfehlung übertragen, Preisstufen abgleichen und bei Preisänderung stoppen. Nur bestätigte Ausführung verbuchen.
- [ ] **v0.5.0 – Action Center und Sell Queue.** Manuelle Postabholung, Teilmengen, private Bestände, HOLD, SELL, REVIEW, abgebrochene Queue und Rückläufer prüfen.
- [ ] **v1.0.0 – Wiederverkauf.** Auf dem Mac vom Import bis zum verbuchten Verkauf durchspielen. Beispielrechnung aus dem Konzept, Neustart und doppelte Ereignisse testen. Addon-Installation, Wiederherstellung und Ressourcenverbrauch prüfen. Installationsanleitung abschließen.
- [ ] **v1.1.0 – Berufe.** Charaktere, Rang, exakter Skill, Aktivschalter und Rezeptkenntnis speichern. Unbekannte Werte und manuelle Korrekturen erhalten.
- [ ] **v1.2.0 – Verarbeitung.** Alchemy, Disenchanting und Tailoring mit direktem Verkauf vergleichen. Fehlendes Rezept und unsichere Ausbeute testen.
- [ ] **v1.3.0 – Produktionsketten.** Weitere Berufe, Transfers und mehrstufige Verarbeitung ohne doppelte Materialzuweisung prüfen.
- [ ] **v1.4.0 – Dashboard und Push.** Auswertungen gegen Handelsbuch abgleichen. Veraltete oder doppelte Benachrichtigungen unterdrücken.
- [ ] **v1.5.0 – Backtesting.** Zeitlich getrennte Testdaten verwenden. Prognosefehler, unverkaufte Ware und realisierte Gewinne separat ausweisen.
- [ ] **Optionale spätere Cloud-Migration bei Bedarf.** Wiederherstellung aus lokalem Backup, geschützte Verbindung und unabhängigen Betrieb bei ausgeschaltetem Mac prüfen.

## Offene Prüfungen

Kein Client-Build getestet, keine Live-API-Antwort validiert, kein Deployment erfolgt. Die Abrufregeln des Datenanbieters und die Clientgrenzen aus Abschnitt 8 des Konzepts vor dem jeweiligen Schritt erneut prüfen.
