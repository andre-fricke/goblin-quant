# GoblinQuant Probe 0.1.0

Separater, lesender Test für WoW Forever 1.60.1 (Interface 16001). Keine Käufe, Postabholung oder Änderungen an GoblinQuant. Nur offline getestet. Keine Verbindung zur Mac-App.

1. WoW beenden. Den Ordner GoblinQuantProbe neben GoblinQuant in Interface/AddOns kopieren. Die Datei GoblinQuantProbe.toc muss direkt im neuen Ordner liegen. WoW starten und das Addon aktivieren.
2. Am Horde-AH auf EU PvP in Thunder Bluff, Orgrimmar oder Undercity die automatische GoblinQuant-Prüfung abwarten und das GQ-Fenster schließen. Das AH geöffnet lassen. Keine weiteren Suchen gleichzeitig starten.
3. `/gqprobe scan` prüft Rugged Leather, Purple Lotus und Raw Winter Squid. Alternativ prüft `/gqprobe scan 8170 8831` eine eigene Liste mit bis zu fünf verschiedenen Item-IDs. Keine Verbindung zu einem Kaufvorschlag. Die Testliste ist keine Handelsauswahl.
4. Ergebnis im Chat fotografieren. „full“ bedeutet vollständige Antwort des Clients, auch wenn null Preisstufen vorhanden sind. „own“ zählt als eigene erkannte Stücke, „unknown“ Stücke mit unklarer Zuordnung. Zeit je Artikel ab Anfrage, Gesamtzeit einschließlich Wartepausen. Fehlende Antworten und unvollständige Treffer sind keine Aussage zur Verfügbarkeit.
5. AH schließen. Vor dem geschlossenen Briefkasten `/gqprobe events` eingeben, Briefkasten öffnen und schließen. Nach 60 Sekunden erscheint die zweite Zusammenfassung. Nichts abholen. Diese freiwillige Beobachtung zählt bis zu 20 verschiedene Ereignissignaturen zu AH, Post und Gold. Nur Namen der Ereignisse, Argumenttypen und Häufigkeiten werden festgehalten. Ein Datentyp belegt keine stabile Transaktions-ID.
6. `/gqprobe last` wiederholt den letzten Bericht. `/gqprobe stop` beendet eine laufende Prüfung. Bis zu acht Berichte mit Build, Zeit und ggf. Preisstufen bleiben lokal in GoblinQuantProbeLog. Kein automatischer Upload. Nach dem Test kann das Addon deaktiviert werden.
