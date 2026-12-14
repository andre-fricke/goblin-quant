# GoblinQuant

Zu Beginn CONCEPT.md, ROADMAP.md, CHANGELOG.md und den lokalen Git-Status lesen. Bestehende Änderungen respektieren. Bei Widersprüchen aktuelle Nutzerentscheidungen in der Planung nachführen.

- Nur WoW Forever. Aktuellen Build prüfen und Annahmen als solche kennzeichnen. Keine APIs anderer Spielversionen übernehmen.
- Für Apple Silicon eine eigenständige GoblinQuant.app mit eingebetteter Python-Laufzeit und SQLite planen. Das Lua-Addon bleibt separat. Keine externen Dienste für den Kernbetrieb voraussetzen.
- Englische Oberfläche, englischer Code und deutsche Dokumentation. Keine fest verdrahteten Charaktere, Preise oder Geheimnisse.
- Den kleinsten überprüfbaren Abschnitt der Roadmap umsetzen. Keine späteren Module auf Vorrat implementieren. Mit der Implementierung erst nach dem Planungsauftrag und einer entsprechenden Nutzeranweisung beginnen.
- Kauf und Posting bleiben spielerbestätigt. Briefkasten manuell. Privaten Bestand schützen.
- Geldwerte in Kupfer rechnen. Simulation von echten Transaktionen trennen. Kosten, Teilmengen, Rundung, doppelte Ereignisse und veraltete Daten testen.
- Am Ende erledigte Punkte, offene Risiken, geprüfte Builds, Testergebnisse und nächsten Schritt in der Roadmap aktualisieren. Fachliche Änderungen in CONCEPT.md und Releases im Changelog nachführen. Für ein freigegebenes Release VERSION auf X.Y.Z setzen. Der Push dieser Änderung auf main veröffentlicht die getestete Mac-ZIP samt Prüfsumme und erzeugt den Tag vX.Y.Z. Bei normalen Entwicklungscommits VERSION unverändert lassen.
