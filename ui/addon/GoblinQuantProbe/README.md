# GoblinQuant Probe 0.2.0

Separater, lesender Test für WoW Forever 1.60.1 (Interface 16001). Keine Käufe, Postabholung oder Änderungen an GoblinQuant. Nur offline getestet. Keine Verbindung zur Mac-App.

1. WoW beenden. Den Ordner GoblinQuantProbe neben GoblinQuant in Interface/AddOns kopieren. Die Datei GoblinQuantProbe.toc muss direkt im neuen Ordner liegen. WoW starten und das Addon aktivieren.
2. Am Horde-AH auf EU PvP in Thunder Bluff, Orgrimmar oder Undercity die automatische GoblinQuant-Prüfung abwarten und das GQ-Fenster schließen. Das AH geöffnet lassen. Keine weiteren Suchen gleichzeitig starten.
3. `/gqprobe scan` prüft Rugged Leather, Purple Lotus und Raw Winter Squid. Alternativ prüft `/gqprobe scan 8170 8831` eine eigene Liste mit bis zu fünf verschiedenen Item-IDs. Keine Verbindung zu einem Kaufvorschlag. Die Testliste ist keine Handelsauswahl.
4. Ergebnis im Chat fotografieren. „full“ bedeutet vollständige Antwort des Clients, auch wenn null Preisstufen vorhanden sind. „own“ zählt als eigene erkannte Stücke, „unknown“ Stücke mit unklarer Zuordnung. Zeit je Artikel ab Anfrage, Gesamtzeit einschließlich Wartepausen. Fehlende Antworten und unvollständige Treffer sind keine Aussage zur Verfügbarkeit.
5. AH schließen. Vor dem geschlossenen Briefkasten `/gqprobe events` eingeben, Briefkasten öffnen und schließen. Nach 60 Sekunden erscheint die zweite Zusammenfassung. Nichts abholen. Diese freiwillige Beobachtung zählt bis zu 20 verschiedene Ereignissignaturen zu AH, Post und Gold. Nur Namen der Ereignisse, Argumenttypen und Häufigkeiten werden festgehalten. Ein Datentyp belegt keine stabile Transaktions-ID.
6. `/gqprobe last` wiederholt den letzten Bericht. `/gqprobe stop` beendet eine laufende Prüfung. Bis zu acht Berichte mit Build, Zeit und ggf. Preisstufen bleiben lokal in GoblinQuantProbeLog. Kein automatischer Upload. Nach dem Test kann das Addon deaktiviert werden.

## Briefkasten prüfen · 0.2.0

Bei beendetem Spiel den bisherigen Ordner GoblinQuantProbe durch die neue Version ersetzen. GoblinQuant bleibt unverändert. Kein zusätzlicher Eintrag in der Mac-App erforderlich.

1. Vor dem geschlossenen Briefkasten `/gqprobe mail` eingeben.
2. Innerhalb von 30 Sekunden öffnen. Offen lassen, bis die Ausgabe erscheint. Keine Nachricht öffnen, nichts abholen. Bei anderen Addons mit automatischer Abholung diese Funktion vorher ausschalten.
3. Ausgabe im Chat prüfen. Bei leerem Briefkasten werden „0/0 visible“ und „Empty inbox“ erwartet. Ohne bestätigte Aktualisierung meldet das Addon einen Abbruch. „Partial inbox“ kennzeichnet eine unvollständige Liste.
4. Zum Vergleich den Briefkasten schließen und die Prüfung wiederholen. `/gqprobe last` zeigt den letzten Bericht erneut. Für einen späteren Test reichen bereits vorhandene AH-Nachrichten.

„attached“ ist der noch anhängende Betrag in Kupfer. „seller_temp_invoice“ kennzeichnet eine angekündigte Zahlung. „raw 4-8“ sind numerische Rückgabepositionen der Rechnung, deren Bedeutung hier noch nicht bestätigt ist. „?“ steht für einen fehlenden Wert. Ablauf und Abbruch sind nur mögliche Treffer anhand der lokalen Betreffvorlagen des Clients. Die Prüfung speichert weder Betreff noch Namen oder Nachrichtentext. Die letzten acht Diagnoseberichte bleiben lokal gespeichert. Die Chatansicht zeigt maximal sechs Kandidaten.

Jeder Aufruf erzeugt eine Momentaufnahme. Mehrere identische Nachrichten können zu verschiedenen Auktionen gehören. Ein Index oder gleicher Betrag identifiziert keinen Beleg. Kein automatischer Abgleich, keine Buchung und kein Nachweis einer Abholung. Die Oberfläche wurde mit simulierten Antworten getestet. Die Live-Prüfung der Postdaten steht aus.

Grundlage für die zu prüfenden Schnittstellen sind die [API-Notizen zu Forever 1.60.1](https://github.com/matejkadlec/forever-addons/blob/master/docs/forever-api-notes.md#mail).
