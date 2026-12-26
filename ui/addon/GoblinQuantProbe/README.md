# GoblinQuant · integrierte Diagnose ab 0.5.12

## Einzelnen Handel verfolgen

Das Hauptaddon wird bei verbundenem Forever-Ordner nach dem Mac-App-Update synchronisiert. WoW einmal vollständig neu starten. Die separate Probe kann deaktiviert bleiben. Ihre bisherigen Daten bleiben getrennt. Nur für die frühere eigenständige Probe gilt noch der Befehl /gqprobe statt /gq probe. Die Probe bucht nichts. Kauf, Abholung und Einstellung erfolgen ausschließlich von Hand. Nur ein Testlos pro Charakter. Möglichst mit sonst leerer Post und ohne weitere Auktionen desselben Artikels testen. Automatische Postabholung ausschalten.

| Zeitpunkt | Befehl und Kontrolle |
|---|---|
| Vor dem Test | `/gq probe lot` zeigt den Status. `No tracked lot.` ist der erwartete Startzustand. |
| Nach einem separat freigegebenen Kauf | `/gq probe track ITEM_ID MENGE GESAMTKOSTEN` in Kupfer. Beispiel für zwei Linen Cloth zu je 18c ist `/gq probe track 2589 2 36`. Den tatsächlich gezahlten Gesamtbetrag einsetzen. |
| Vor dem Öffnen des Briefkastens | `/gq probe mail`, öffnen, Ergebnis abwarten. Bei „Buyer matches“ die Menge selbst prüfen und abholen. Bei REVIEW oder einer Abweichung nichts weiter tun und die Ausgabe sichern. |
| Vor dem Klick auf Post | Alle Einheiten des Testloses in einer Auktion vorbereiten. `/gq probe post STÜCKPREIS GESAMTKAUTION` in Kupfer. Beispiel bei 20c je Stück und 1c Kaution für die gesamte Auktion ist `/gq probe post 20 1`. Erst nach „Watching“ innerhalb von 60 Sekunden genau einmal manuell einstellen. |
| Nach dem Klick | Im AH bleiben, keine weiteren Goldbewegungen. Vier Sekunden nach der Erstellung erscheint die Auswertung. „unverified“ bedeutet, dass die eigene Auktion im Client nicht verifiziert werden konnte. Bei Zeitüberschreitung nicht erneut einstellen. |
| Sobald Post eintrifft | Vor dem Öffnen erneut `/gq probe mail`. Ergebnis vor der Abholung sichern. Bei angekündigter Zahlung auf die Auszahlung warten. Rückläufer manuell prüfen. Bei REVIEW die Zuordnung offenlassen. |
| Nach passendem Verkäuferbeleg | Bei „If correct, collect only this payout“ zuerst selbst Zuordnung und Betrag prüfen. Nur diese eine Zahlung abholen. Briefkasten schließen, erneut `/gq probe mail` eingeben, öffnen und Auswertung abwarten. Währenddessen keine anderen Goldbewegungen. |
| Bestätigung | Innerhalb von drei Minuten nach der ersten passenden Abfrage bei leerem Briefkasten die angezeigte Auktionsnummer prüfen und `/gq ledger confirm AUKTIONSNUMMER` eingeben. Dies speichert den bestätigten Verkauf und beendet das Testlos. `/gq ledger` zeigt die Bilanz, `/gq ledger show AUKTIONSNUMMER` die Einzelabrechnung. |
| Nach Abschluss | `/gq probe last` wiederholt den letzten Bericht. `/gq probe clear` entfernt nur die Testzuordnung. Keine Auktion und keine Post wird verändert. |

Der Test nutzt die gemeldete Auktionsnummer und, sofern geladen, den Artikel und die Menge in der Liste eigener Auktionen. Kein aktives Nachladen dieser Liste. Der Empfängerbericht liefert bisher keine nachgewiesene gemeinsame Auktionsnummer. Die Probe vergleicht den Rechnungsnamen mit dem lokalisierten Itemnamen und prüft Beträge und Menge. Der Abgleich ist ein Vorschlag. Bei mehreren Briefen, Teilverkäufen oder fehlenden Angaben bleibt die Zuordnung offen. Bestätigte Verkäufe und das aktive Los überstehen einen regulären Logout. Das kurze Zeitfenster zwischen Verkaufsbeleg und Bestätigung ist an die aktuelle Sitzung gebunden. Bei einem Abbruch nach Abholung bleibt der Verkauf ungeklärt. Zwei Verkäuferbriefe sperren die Zuordnung für dieses Los auch nach Entfernung eines Briefes. Die Meldung REVIEW erfordert eine manuelle Prüfung außerhalb des Handelsbuchs. Kein Überschreiben, keine automatische Nachbuchung. Bei einem alten, bereits abgeschlossenen Testlos aus 0.5.12 zunächst mit `/gq probe lot` prüfen und nur die erledigte Zuordnung mit `/gq probe clear` entfernen. Während der kurzen Ereignismessung nicht neu laden.

Die Interpretation der Rechnungsfelder 4 bis 7 als Gesamtpreis, Stückzahl, Kaution und Gebühr ist eine zu prüfende Hypothese. Bei einem vollständig verkauften Testlos gilt als Kontrollrechnung für die Gebühr der Gesamtverkaufspreis plus Kaution abzüglich angehängtem Geld. Die Nettoänderung ergibt sich aus dem angehängten Geld abzüglich Einkauf und Kaution. Diese Schätzung belegt keine Auszahlung. Dafür den Goldstand direkt vor und nach manueller Abholung vergleichen. Mehrfaches Lesen erzeugt keine Handelsbuchung.

## Weitere Befehle

Lesender Test für WoW Forever 1.60.1 (Interface 16001). Keine Käufe, Postabholung oder Änderungen an GoblinQuant. Nur offline getestet. Die Diagnoseberichte bleiben lokal.

1. Mit `/gq info` die installierte Version prüfen.
2. Am Horde-AH auf EU PvP in Thunder Bluff, Orgrimmar oder Undercity die automatische GoblinQuant-Prüfung abwarten und das GQ-Fenster schließen. Das AH geöffnet lassen. Keine weiteren Suchen gleichzeitig starten.
3. `/gq probe scan` prüft Rugged Leather, Purple Lotus und Raw Winter Squid. Alternativ prüft `/gq probe scan 8170 8831` eine eigene Liste mit bis zu fünf verschiedenen Item-IDs. Keine Verbindung zu einem Kaufvorschlag. Die Testliste ist keine Handelsauswahl.
4. Ergebnis im Chat fotografieren. „full“ bedeutet vollständige Antwort des Clients, auch wenn null Preisstufen vorhanden sind. „own“ zählt als eigene erkannte Stücke, „unknown“ Stücke mit unklarer Zuordnung. Zeit je Artikel ab Anfrage, Gesamtzeit einschließlich Wartepausen. Fehlende Antworten und unvollständige Treffer sind keine Aussage zur Verfügbarkeit.
5. AH schließen. Vor dem geschlossenen Briefkasten `/gq probe events` eingeben, Briefkasten öffnen und schließen. Nach 60 Sekunden erscheint die zweite Zusammenfassung. Nichts abholen. Diese freiwillige Beobachtung zählt bis zu 20 verschiedene Ereignissignaturen zu AH, Post und Gold. Nur Namen der Ereignisse, Argumenttypen und Häufigkeiten werden festgehalten. Ein Datentyp belegt keine stabile Transaktions-ID.
6. `/gq probe last` wiederholt den letzten Bericht. `/gq probe stop` beendet eine laufende Prüfung. Bis zu acht Berichte mit Build, Zeit und ggf. Preisstufen bleiben lokal in GoblinQuantDiagnostics. Kein automatischer Upload. Nach dem Test ist kein Umbau erforderlich.

## Briefkasten prüfen

Im Hauptaddon die Diagnose mit /gq probe aufrufen.

1. Vor dem geschlossenen Briefkasten `/gq probe mail` eingeben.
2. Innerhalb von 30 Sekunden öffnen. Offen lassen, bis die Ausgabe erscheint. Keine Nachricht öffnen, nichts abholen. Bei anderen Addons mit automatischer Abholung diese Funktion vorher ausschalten.
3. Ausgabe im Chat prüfen. Bei leerem Briefkasten werden „0/0 visible“ und „Empty inbox“ erwartet. Ohne bestätigte Aktualisierung meldet das Addon einen Abbruch. „Partial inbox“ kennzeichnet eine unvollständige Liste.
4. Zum Vergleich den Briefkasten schließen und die Prüfung wiederholen. `/gq probe last` zeigt den letzten Bericht erneut. Für einen späteren Test reichen bereits vorhandene AH-Nachrichten.

„attached“ ist der noch anhängende Betrag in Kupfer. „seller_temp_invoice“ kennzeichnet eine angekündigte Zahlung. „raw 4-8“ sind numerische Rückgabepositionen der Rechnung, deren Bedeutung hier noch nicht bestätigt ist. „?“ steht für einen fehlenden Wert. Ablauf und Abbruch sind nur mögliche Treffer anhand der lokalen Betreffvorlagen des Clients. Die Prüfung speichert weder Betreff noch Namen oder Nachrichtentext. Die letzten acht Diagnoseberichte bleiben lokal gespeichert. Die Chatansicht zeigt maximal sechs Kandidaten.

Jeder Aufruf erzeugt eine Momentaufnahme. Mehrere identische Nachrichten können zu verschiedenen Auktionen gehören. Ein Index oder gleicher Betrag identifiziert keinen Beleg. Kein automatischer Abgleich, keine Buchung und kein Nachweis einer Abholung. Die Oberfläche wurde mit simulierten Antworten getestet. Die Live-Prüfung der Postdaten steht aus.

Grundlage für die zu prüfenden Schnittstellen sind die [API-Notizen zu Forever 1.60.1](https://github.com/matejkadlec/forever-addons/blob/master/docs/forever-api-notes.md#mail).
