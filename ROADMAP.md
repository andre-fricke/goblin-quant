# GoblinQuant · Roadmap

Stand 01.01.2027 · Release-Stand 0.5.16. Veröffentlichung über den signierten Mac-Build. Die folgenden Versionsnummern sind Planungsziele. Der Abschnitt „Entwicklungsverlauf“ dokumentiert frühere Entscheidungen und damalige Prüfstände.

## Ziel bis 1.0

Eine Wiederverkaufssitzung auf WoW Forever EU PvP Horde soll in fünf bis zehn Minuten aktiver Zeit möglich sein. Der Spieler sieht, was er zu welchem Höchstpreis kaufen kann, was nach der manuellen Postabholung ansteht und wie viel Gold nach allen Kosten tatsächlich übrig bleibt. Auch eine leere Einkaufsliste mit nachvollziehbarem Grund ist ein gültiges Ergebnis.

Wir messen den bestätigten Nettogewinn je aktiver Minute über abgeschlossene Handelsdurchläufe. Daneben zeigen wir die gesamte aktive Zeit einschließlich erfolgloser Prüfungen, gebundenes Kapital, überfällige Ware und offene Verluste. Heute gibt es dafür erst simulierte Werte. Die Regeln stehen im [Gesamtkonzept](CONCEPT.md).

## Bestandsaufnahme zu 0.5.3

| Bereich | Geprüfter Stand | Offener Nachweis |
|---|---|---|
| Mac und Marktarchiv | Lokale App, Updates, stündliche Importe, Detailhistorie, private Berichte | Laufzeit und Speicher auf dem M1, Auswirkung von Standby und fehlenden Stunden |
| Papierhandel | Getrennte Depots, Teilverkäufe, Kautionen, Ausstiege, Gruppen und Kaufzeiten | Abweichung von tatsächlich verfügbaren Mengen, Verkaufszeiten und Kautionsrundung |
| Marktvergleich | Gemeinsames Budget je Strategie und historische Kautionen im täglichen Replay | Zeitgleicher Vergleich mit neuen, bei der Entwicklung unbekannten Marktständen |
| Addon | Preisstufen und Budgetprüfung für eine allgemeine Vorauswahl | Identität der Strategie, vollständige Zuordnung von Vorschlag zu AH-Prüfung |
| Wiederverkauf | Ablauf und Schutzregeln spezifiziert | Bestätigte Käufe, Post, Bestand, Verkauf, Rückläufer und Erlöse durchgängig abstimmen |

Die Anwendung hat zwei verschiedene Entscheidungswege. Die Simulation nutzt die Strategie in trading.py. Die automatische Liste in exchange.references und der manuelle Export im Dashboard verwenden bridge.recommendations. Dort werden bis zu 24 Kandidaten nach Bruttochance vorausgewählt. Das Addon prüft danach unter anderem Gebühren und Budget. Eine im Dashboard gewählte Vergleichsstrategie steuert diese Vorauswahl derzeit nicht. Ein Listeneintrag belegt weder einen Kauf noch einen Verkauf.

## 0.5.4 · Zeitaufwand im Marktvergleich

- [x] Vor dem AH-Abgleich die Auswirkung von einem oder zwei täglichen Besuchen im Vergleich zu jedem Marktstand messen. Standardzeiten sind 20 Uhr und 9 plus 20 Uhr in Europe/Berlin. Manuelle Zeiten sind wählbar. Laufende Papierdepots und Addon bleiben unverändert.
- [x] 140 Python-Tests und drei Node-Tests lokal bestanden, beide UI-Skripte syntaktisch geprüft. Darunter Offline-Teilverkäufe, Kaution bei verpassten Terminen, verspätete Importe, 24-Stunden-Preisänderung, Sommerzeit, Dashboard und Bericht. Kein neuer Forever-Client geprüft, bisherige Referenz 1.60.1.71427.
- [ ] Den ersten gemeinsamen Bericht nach dem Update auf Zahl der Besuche, verpasste Termine, Vermögen, realisierten Gewinn und Postings prüfen. Laufzeit des dreifachen Vergleichs auf dem M1 messen. Die Annahme sofortiger Wiederverkäufe nach Abholung im nächsten AH-Abgleich prüfen. Tatsächlicher Aufwand und bestätigte Erlöse bleiben offen.

## 0.5.5 · Uhrzeiten und zusätzlicher Besuch

- [x] Vor dem AH-Abgleich 24 Einzelstunden, 276 Paare und 2.024 Dreierpläne je Strategie vergleichen. Die zusätzliche dritte Sitzung bei festem Paar getrennt ausweisen. Manuelle Dreierpläne, fortsetzbare Tagesberechnung, Dashboard und privater Bericht sind umgesetzt.
- [x] Lokal 144 Python- und drei Node-Tests bestanden. UI-Syntax geprüft. Vollständiger Durchlauf mit synthetischen Marktdaten sowie Abgleich mit dem ausführlichen Replay für verpasste Termine, Verspätungen, Teilverkäufe und Kautionen. Kein neuer Forever-Client geprüft, Referenz 1.60.1.71427. Keine Änderung am Addon.
- [ ] Ersten vollständigen Vergleich auf dem M1 prüfen. Laufzeit, verpasste Termine, Gleichstände und Restbestände bewerten. Eine Auswahl für spätere Wochen separat festhalten, bevor neue Daten eingehen. Bei der Suche über viele Zeitpläne besteht ein hohes Risiko der Überanpassung. Danach den Weg der Empfehlung zum tatsächlichen AH-Angebot prüfen.

## 0.5.6 · Tagesvergleich nach dem Update

- [x] Fehler beim Wechsel von 0.5.4 auf 0.5.5 mit späterem Marktimport reproduziert und behoben. Der neue Test prüft die Suche, den erneuten Aufruf am selben Tag und die unveränderte Marktdatenbank. 145 Python- und drei Node-Tests lokal bestanden. Addon unverändert. Kein aktueller Client geprüft, bisherige Referenz 1.60.1.71427.
- [x] Nach dem Update wurden die Zwischenstände 24, 300 und 2.324 im Export bestätigt. Der nächste fachliche Schritt bleibt der Abgleich der AH-Empfehlungen.

## 0.5.7 · Conservative prüfen

- [x] Gewinnbeiträge nach Item und Tag, gleiche Besuchszeiten für die Adaptive-Varianten, Vergleich ohne die drei stärksten positiven Items und bei halber Verkaufskapazität. Die ausgewählten Zeiten bleiben für sieben Tage fest. Der Abgleich mit späteren Marktständen wird getrennt angezeigt.
- [x] 147 Python- und drei Node-Tests lokal bestanden. Beide UI-Skripte syntaktisch geprüft und die Ausgabe des Dashboard-Endpunkts in Node mit simulierten Anzeigeelementen verarbeitet. Chromium war lokal nicht verfügbar. Keine Addon-Änderung, kein neuer Forever-Client geprüft, Referenz 1.60.1.71427.
- [ ] Ersten privaten Bericht auf Konzentration, Tage mit Verlust, modellierte Verkäufe und tatsächlich verfügbare Marktstunden prüfen. Nach sieben Tagen feste Zeitpläne mit Referenzen vergleichen. Eine Bestätigung durch Spielertransaktionen und die visuelle Prüfung auf dem M1 stehen aus.

## 0.5.8 · Dashboard vereinfachen

- [x] Depot, Strategievergleich, historische Untersuchungen und Einstellungen getrennt. Die Preisprüfung bleibt allgemein.
- [x] 147 Python- und vier Node-Tests lokal bestanden. Skripte und Rendering mit synthetischen API-Daten und simulierten DOM-Elementen geprüft. Kein neuer Forever-Client geprüft, Referenz 1.60.1.71427. Addon unverändert.
- [ ] Darstellung und Bedienung auf dem Mac prüfen. Danach den Strategieabgleich mit der allgemeinen AH-Liste testen.

## 0.5.9 · Empfehlung und AH-Prüfung zuordnen

- [x] Fester Testmarkt mit zwei allgemeinen Vorschlägen und einem V3-Kauf. Manueller Export und automatische Referenz verwenden dieselbe gespeicherte Entscheidung. Allgemeine Liste bleibt Standard. Keine Käufe.
- [x] Ein Ergebnis je Vorschlag und Prüflauf. Teilmengen, Eigenangebote, Preissprung, Budget, falscher Markt, Verfall, fehlende Stufen, Zeitüberschreitung, Listenlimit und Wiederholungen geprüft. AH1 bleibt allgemein.
- [x] 152 Python- und vier Node-Tests lokal bestanden. Beide Skripte syntaktisch geprüft. Lua-Test mit texlua und simuliertem Forever 1.60.1.71427, vollständiger Rückweg für 20, 7 und ungeprüfte Einheiten. Keine Liveprüfung am Mac oder im Spiel. Der Mac-Build prüft zusätzlich mit Lua 5.1.
- [ ] Am aktuellen Forever-Client Build und Markt erfassen. Bei mindestens drei verschiedenen frischen Marktständen Plan und Ergebnis manuell gegenprüfen. Jede Abweichung erklären. Das ist eine Funktionsprüfung, kein Rentabilitätsnachweis.

## 0.5.10 · Stabile Signatur für den Anmeldeschlüsselbund

- [x] Eigenes Code-Signing-Zertifikat über ein GitHub Actions Secret vorgesehen. Isolierter Signierjob, keine systemweite Vertrauensänderung. Der Updater prüft Zertifikatswechsel vor dem Start der neuen App.
- [x] Lokal 153 Python- und vier Node-Tests bestanden. Erstkonfiguration mit simulierter GitHub CLI auf versehentliches Überschreiben geprüft. [Mac-Test](https://github.com/andre-fricke/goblin-quant/actions/runs/50906135812) mit kurzlebiger Testidentität, zwei Revisionen, signiertem Paket und Update inklusive Neustart bestanden. Keine Änderungen am Addon, kein neuer Forever-Client geprüft. Bisherige Referenz 1.60.1.71427.
- [x] Signatur eingerichtet, Release 0.5.10 veröffentlicht und Schlüsselbundfreigabe erteilt. Bei jedem Update bis einschließlich 0.5.13 erneute Nachfrage trotz „Always Allow“. Beim Neustart derselben Version keine Nachfrage.

## 0.5.11 · AH-Status und unabhängiger Strategievergleich

- [x] Menüleiste, Trading und Addon unterscheiden leere Listen und fehlende Prüfgrundlagen. Addon im Offline-Test ohne Suchanfragen bei leerer, ausstehender und abgelaufener Referenz.
- [x] V2 und V3 mit jeweils 100g pro Woche in zwei getrennten Wochen ab dem ersten gemeinsamen frischen Marktstand prüfen. Tagesstände, Lücken, Prognosefehler, Ausstiege, Kapitalbindung, Kautionen, Rückgang, Gruppenvergleich und Urteil unter Research und im privaten Bericht. Kriterien im Gesamtkonzept.
- [x] 160 Python- und fünf Node-Tests lokal bestanden. Beide UI-Skripte geprüft. Addon mit texlua und simuliertem Forever 1.60.1.71427 geprüft. Kein aktueller Live-Client verfügbar.
- [ ] Anzeige und Schlüsselbundfreigabe auf dem M1 kontrollieren. Drei frische V3-Scans bleiben offen. Nach 336 Stunden Abdeckung, Anzahl ausgereifter Käufe und Gruppenvergleich prüfen.

## 0.5.12 · Diagnose im Hauptaddon

- [x] Installation über das bestehende Paket und Aufruf über `/gq probe`. Offline unter Python 3.12 auf dem verfügbaren Stand 165 Python- und fünf Node-Tests bestanden. Lua-Szenarien mit texlua und simulierten Forever-Builds 71427 und 71542 geprüft, einschließlich Testlos, Watchlist und getrennter Speicherung.
- [x] **Live · 22.12.2026.** `/gq info` meldete 0.5.12 auf Forever 1.60.1.71619. `/gq probe lot` und die integrierte Diagnose funktionierten.

## Nächste Schritte in Reihenfolge

### 1 · Machbarkeit und erster vollständiger Durchlauf

**Aktuell in Phase 1.** Ziel ist der erste belegte Wiederverkauf bis zum abgeholten Gold. Die laufende Datensammlung und V2/V3 bleiben unverändert. V4 und weitere Optimierungen haben bis zum Praxisnachweis keine Priorität. Frühere Prüfaufträge zu V3 laufen unabhängig.

- [x] **22.12.2026 · Bestandsaufnahme.** Auf Build 71542 zwei gespeicherte V3-Prüfungen mit je einem Kandidaten über dem Limit. Das Addon überwacht Suchergebnisse und Goldänderungen. Eine eindeutige Kauf-, Post- und Verkaufszuordnung fehlt.
- [x] **Offline · 22.12.2026.** Drei Tests mit `python3 -m unittest -v test_lot_audit` unter Python 3.12 bestanden. `lot_audit.py` prüft Testbelege für ein homogenes Los mit einem aktiven Stapel. 25 von 40 verkauft ergeben 4g 93s 75c und 6g 30s übrigen Einstand. Nach Rücklauf, 1s 80c verlorener Kaution und Wiederverkauf bleiben 7g 88s 20c. Wiederholtes Einlesen, widersprüchliche Belege, Reserve und Itemlimit geprüft. Keine Clientanbindung. Teilabrechnungen innerhalb eines Stapels bleiben zur Prüfung offen.
- [x] **22.12.2026 · Test vorbereitet.** [GoblinQuant Probe](ui/addon/GoblinQuantProbe/README.md) läuft getrennt von der Mac-App und V3. `texlua verify_probe.lua` mit simuliertem Build 71542 prüft u. a. eigene und unklare Mengen, verspätete bzw. unvollständige Antworten, Abbruch, Datenminimierung und Zeitlimit. Drei Tests für das isolierte Handelsbuch bestanden. ZIP-Inhalt geprüft. Kein Live-Nachweis.
- [x] **Live · 22.12.2026 · Forever 71542, Probe 0.1.0.** 20:53:33–20:53:35, unabhängig von V3. 3/3 vollständige Antworten in 2,2 s einschließlich zweier programmierter Pausen zu je 1 s. Jeweils rund 0,1 s Antwortzeit. Rugged Leather #8170 mit 75, Purple Lotus #8831 mit 58 und Raw Winter Squid #13755 mit 51 Preisstufen. Kein Timeout. Eigene und unklare Mengen jeweils null. Erkennung tatsächlich eigener Ware, größere Listen und Reload-Verhalten bleiben ungeprüft.
- [x] **Live · Briefkasten.** 20:55:24–20:56:24 je einmal `MAIL_SHOW()` und `MAIL_INBOX_UPDATE()` ohne Argumente. Der Bericht gruppiert Ereignisse und belegt keine Reihenfolge. Beide können eine erneute Prüfung anstoßen. Keine Zuordnung zu einem Verkauf oder Zahlungseingang aus diesen Meldungen allein.
- [x] **22.12.2026 · Probe 0.2.0 vorbereitet.** Der Spieler bestätigt, dass der Briefkasten beim vorherigen Ereignistest leer war. Die neue Prüfung `/gqprobe mail` unterscheidet leere, teilweise geladene und fehlende Antworten. Offline mit simuliertem Build 71542 aus dem entpackten ZIP getestet, einschließlich wiederholter Abfrage, Käufen, Verkäufen, ausstehenden Zahlungen, möglichen Rückläufern und Ausschluss privater Texte. Bestehende Scan- und Ereignistests sowie drei isolierte Buchhaltungstests bestanden. Ohne Buchung oder dauerhafte Belegkennung.
- [x] **Live · 22.12.2026 · Leerer Briefkasten.** Probe 0.2.0 auf Forever 71542 meldete um 21:14:48 nach 3,8 s ab Befehlsstart 0/0 sichtbar, 0 AH-Kandidaten, 0 übersprungen und „Empty inbox“. Stimmt mit dem vom Spieler bestätigten Leerstand überein. Keine Abholung oder Buchung. Keine Aussage über die Erkennung befüllter Post.
- [x] **Live · 22.12.2026 · Kaufbeleg, Build 71542.** Spieler bestätigt einen Kauf von 1 × Linen Cloth (#2589) für 18 Kupfer. Zwei getrennte Aufrufe von `/gqprobe mail` um 21:19:21 und 21:19:36 ergaben jeweils 1/1 sichtbar, einen buyer-Beleg mit 1 Stück, 0c angehängtem Geld und Rohwerten 18/1/0/0/0. Werte 4 und 5 passen in diesem Einzelfall zu Preis und Menge. Stück- versus Gesamtpreis offen. Zwei gleiche Beobachtungen eines Kaufs belegen keine eindeutige ID oder automatische Dublettenprüfung. Keine Buchung durch die Probe.
- [x] **Live · 22.12.2026 · Verkaufspost, Build 71542.** Abholung von Linen Cloth im Chat und leerer Briefkasten um 21:23:03 bestätigt. Verkaufsmaske 1 Stück, 15c, 2h, 1c Kaution. Spieler meldet Verkauf, Posting-Ereignis nicht aufgezeichnet. Um 21:26:25 Postfach leer, um 22:35:40 ein seller-Beleg mit 16c Anhang und Rohwerten 15/1/1/0/0. Auszahlung passt zu 15c plus 1c Kaution. Keine allgemeine Gebührenregel oder genaue Auszahlungsdauer ableiten. Ohne Item-ID im Bericht nur manuell zugeordnet.
- [x] **Live · 22.12.2026 · Erster manueller Testhandel abgeschlossen.** 22:37:44 Eingang 16c, Goldstand 99g 99s 81c → 99g 99s 97c. Um 22:37:58 Briefkasten 0/0. Ein Stück Linen Cloth, −18c Einkauf, −1c Kaution, +16c inklusive Rückzahlung ergeben −3c. Keine automatische Empfehlung oder Belegzuordnung und kein Rentabilitätsnachweis.
- [x] **Offline · Abrechnung.** Als Regressionstest mit manuell verknüpften Testbelegen übernommen. Die Auszahlung enthält bereits die Kaution. Vier Tests für das isolierte Handelsbuch und die Lua-Tests der Probe bestanden. Wiederholung mit denselben Testkennungen bleibt ohne Doppelbuchung. Echte Belegkennungen sind weiterhin offen.
- [x] **Offline · Probe 0.3.0.** [Anleitung](ui/addon/GoblinQuantProbe/README.md) für ein deklariertes Testlos pro Charakter. Kaufpost, Erstellungsereignis, geladene eigene Auktion und Goldänderung mit Verkaufspost oder möglichem Rückläufer abgleichen. Nur Kandidaten, keine automatischen Buchungen. Tests mit simuliertem Build 71542 aus dem entpackten ZIP bestanden, einschließlich Mehrstückverkauf, fehlender Eigentumsbestätigung, doppelter Post, Kautionsabweichung, Rücklauf und Timeout. Vier Python-Tests für die isolierte Abrechnung bestanden. Kein neuer Live-Nachweis.
- [x] **Live · 22.–23.12.2026 · Zwei Linen Cloth, Build 71619.** Kaufpost 36/2/0/0/0 passt zu 36c gesamt für 2 Stück. Eine Auktion zu 13c je Stück, Artikel und Menge bestätigt, 1c Goldabgang. Verkaufsmeldung zwei Sekunden nach Erstellung. Am Folgetag um 12:56:53 ein passender seller-Beleg mit Namensabgleich und 26/2/1/1/0. 26c brutto plus 1c Kaution abzüglich 1c Gebühr ergeben 26c Anhang. Die Probe erkennt den Kandidaten. Eine gemeinsame Auktions-ID auf der Post ist nicht nachgewiesen. Keine automatische Buchung und keine allgemeine Rundungsregel ableiten.
- [x] **Live · 23.12.2026 · Zweiter manueller Testhandel abgeschlossen.** 99g 99s 60c vor und 99g 99s 86c nach der Abholung bestätigen +26c einschließlich Kautionsrückzahlung. −36c Einkauf, −1c Kaution und +26c ergeben −11c. Beide Testgeschäfte zusammen −14c. Bestätigung durch den Spieler, keine automatische Verbuchung.
- [x] **Offline · 23.12.2026.** Zweiten Durchlauf als Regressionstest mit synthetischen Belegschlüsseln ergänzt. Fünf Abrechnungstests und Lua-Diagnosetests bestanden. Mehrfaches Einlesen derselben Zahlungskennung verändert die Bilanz nicht.
- [x] **26.12.2026 · 0.5.13 · Offline.** Handelsbuch für manuell bestätigte Einzelverkäufe je Charakter. Zwei Verkäuferbriefe sperren das Los. Unterschiedliche Auktionen mit identischen Beträgen werden bei getrennten eindeutigen Prüfungen getrennt geführt. Doppelte Bestätigung derselben Auktionsnummer hat keine Wirkung. 166 Python-Tests, fünf Node-Tests und Lua-Prüfungen mit simulierten Builds 71427, 71542 und 71619 bestanden. Bisher kein Live-Nachweis für die neue Buchung.
- [x] **26.12.2026 · Build 71619, Addon 0.5.13.** Handelsbuch leer, erledigtes Testlos entfernt. Kein weiteres Spielgold eingesetzt.
- [x] **0.5.14 · Offline.** Separate Schlüsselbundkomponente, 169 Python-Tests und fünf Node-Tests bestanden. Der Mac-Build prüft den Zugriff zweier Revisionen im isolierten Schlüsselbund ohne Dialog.
- [x] **29.–30.12.2026 · Live · Build 71619.** General list mit 24 Artikeln geprüft. Nach manueller Prüfung von Preisstufen und neuer Kaufgelegenheit sechs Raw Winter Squid für 240c gekauft. Abweichend vom ursprünglichen Ziel zu 58c je Stück eingestellt. Gold sank beim Einstellen von 99g 97s 46c auf 99g 97s 44c. Ein Verkäuferbrief für alle sechs bestätigt 348c brutto, 1c Erstattung, 17c Gebühr und 332c Anhang. REVIEW in 0.5.14 wegen 2c gezahlter Kaution. Die Ursache der Differenz bleibt offen.
- [x] **0.5.15 · Offline.** Den bisherigen REVIEW-Fall mit neuem Vergleich erneut geprüft. Bei simuliertem Goldzugang von 332c genau eine Buchung über +90c, auch nach erneutem Bestätigen und Neuladen. Fehlerhafte Belege und widersprüchliche Wiederholungen geprüft.
- [x] **Live · 01.01.2027 · Forever 1.60.1.71619.** 0.5.15 hat den vollständigen Verkauf von sechs Raw Winter Squid nach manueller Auswahl und Bestätigung einmal erfasst. Einkauf 240c, gezahlte Kaution 2c, Verkauf 348c, Erstattung 1c, Gebühr 17c, Abholung 332c, Netto +90c. Zweite Anzeige unverändert. Kein Beleg für die Rentabilität der Strategie oder die automatische Verknüpfung mit der ursprünglichen Empfehlung.
- [x] **Mac · 01.01.2027.** Update über die App auf 0.5.15 ohne erneute Passwortabfrage bestätigt.
- [x] **0.5.16 · Offline.** Positionsfenster, Auswahl aus einem aktuellen Angebot, Zuordnung von Kaufpost, manueller Abholung, Posting und Zahlung. Zwei parallele Artikel, +90c und −11c, abgelaufene und unvollständige Preise, doppelte Belege, unterbrochene Abholung, gemischter Bestand und Tooltip mit simulierten Schnittstellen geprüft. 169 Python- und fünf Node-Tests sowie Lua-Tests einschließlich Lua 5.1. Keine neue Strategie.
- [ ] **Als Nächstes ohne Kauf.** Nach vollständigem WoW-Neustart Handelsbuch mit Positionsfenster vergleichen. Bei leerem Bestand einen bestätigten Verkauf und +90c erwarten. Lesbarkeit, Bedienung und vorhandene Client-APIs kontrollieren. Danach erst mit separater Freigabe den Weg von Track bis Confirm prüfen. Keine doppelte Anrechnung auf den Papierhandel. Eine Woche Beobachtung bei ein bis zwei Besuchen täglich nach funktionalem Nachweis.
- [ ] **Danach · Ingame prüfen.** Für den nächsten separat freigegebenen Handel die einmalige Bestätigung, erneute Eingabe und Fortbestand nach Reload prüfen. Teilverkäufe, Rückläufer und abgebrochene Käufe bleiben offen.
- [ ] **Belege verbinden.** Bestätigte Ereignisse und manuelle Ersatzbestätigung für einen Charakter und ein Los abbilden. Testdaten isoliert halten. Bei Neustart, Teilkauf, veränderten Preisen, gemischtem Privatbestand, unbekannter Entnahme und doppelter Post keine doppelte Buchung oder Freigabe. Mengen und Gold vor und nach jedem Schritt abgleichen.

### 2 · Kleiner Handelsassistent

- [ ] Bestehende Bewertungen für wenige liquide Items verwenden. Beim AH-Besuch vorhandene Ware zuerst prüfen, dann aktuelle fremde Angebote, Preisstufen, Reserve und Itemlimit. Auch ohne vorangegangenes API-Signal kaufen können. Bei unvollständigen oder veralteten Daten sperren.
- [ ] Einstellplan bereits vor dem Kauf zeigen. AH und Taschen-Tooltip müssen Aktion, Menge, Preisgrenzen, Stapel, Laufzeit und lokale Uhrzeit konsistent anzeigen. Abholung, verpasstes Fenster, Preissturz und Rückläufer testen. Als Ausgangsregel sofort nach erneuter Prüfung einstellen, sonst HOLD mit nächster Prüfung. Alle Transaktionen bleiben manuell bestätigt.

### 3 · Praxistest nach separater Freigabe

- [ ] Zuerst einen vollständigen Handel auf dem M1 belegen. Vorschlag für den anschließenden Versuch sind 10g Budget, maximal 1g pro Item und 8g gleichzeitig gebunden. Ein bis zwei flexible Besuche täglich über zunächst 7–14 Tage. 30 abgeschlossene Positionen als erste Orientierung anstreben. Bei zu wenig Daten verlängern.
- [ ] Aktive Minuten einschließlich erfolgloser Besuche, bestätigten Nettogewinn, offene Ware, Kautionsverluste, Unterbietungen, manuellen Aufwand und Prognosefehler erfassen. Bei ungeklärtem Gold oder gefährdetem Privatbestand stoppen und zuerst abgleichen.

### 4 · Gezielte Verbesserung und Abnahme 1.0

- [ ] Nur gemessene Hindernisse bearbeiten. Je Änderung vorher Messgröße und späteren Prüfzeitraum festlegen. Bei Bedarf sofortiges Einstellen gegen Warten bei gleichem Kapital und denselben Besuchszeiten prüfen.
- [ ] Abnahme auf dem M1 mit mindestens drei nachvollziehbaren Durchläufen, über mehrere Wochen positivem tatsächlichem Gesamtergebnis einschließlich Verlusten, im Median höchstens zehn Minuten je Besuch und ohne regelmäßige Reparaturen. Installation, Wiederherstellung, private Mengen, korrekte Abrechnung und Bedienung ohne externe Berechnung prüfen. Bei ausbleibendem Nutzen Grenzen dokumentieren und den weiteren Ausbau neu entscheiden.

### 5 · Skalierung

- [ ] Kapital nur nach belegtem Nutzen und Freigabe schrittweise erhöhen. Bei sinkendem Zusatzertrag pro aktiver Minute oder zunehmender Kapitalbindung die Erhöhung stoppen. Neue Strategien, ML und zusätzliche Statistiken bleiben zurückgestellt.

### Nach 1.0

Berufe, Verarbeitung, Produktionsketten, Benachrichtigungen und optionaler Cloud-Betrieb bleiben im Konzept. Ihre Priorität richtet sich nach dem gemessenen Aufwand und Ertrag des direkten Wiederverkaufs. Die zeitliche Validierung aus der früher für 1.5 vorgesehenen Arbeit ist bereits für 0.5.11 eingeplant.

- [ ] **v1.1.0 – Berufe.** Charaktere, Rang, exakter Skill, Aktivschalter und Rezeptkenntnis speichern. Unbekannte Werte und manuelle Korrekturen erhalten.
- [ ] **v1.2.0 – Verarbeitung.** Alchemy, Disenchanting und Tailoring mit direktem Verkauf vergleichen. Fehlendes Rezept und unsichere Ausbeute testen.
- [ ] **v1.3.0 – Produktionsketten.** Weitere Berufe, Transfers und mehrstufige Verarbeitung ohne doppelte Materialzuweisung prüfen.
- [ ] **v1.4.0 – Dashboard und Push.** Auswertungen gegen Handelsbuch abgleichen. Veraltete oder doppelte Benachrichtigungen unterdrücken.
- [ ] **Optionale spätere Cloud-Migration bei Bedarf.** Wiederherstellung aus lokalem Backup, geschützte Verbindung und unabhängigen Betrieb bei ausgeschaltetem Mac prüfen.

## Prüfstand am 21.12.2026

- [x] 0.5.3 mit Adaptive V3, Waylaid Crates, Kautionsrisiko vor dem Kauf, Gruppenlimit, täglichem Marktvergleich und begrenzten Wiederholungen bei API-Fehlern ausgeliefert. [Mac-Build und Veröffentlichung](https://github.com/andre-fricke/goblin-quant/actions/runs/50828752327) und [Apple-Silicon-Build](https://github.com/andre-fricke/goblin-quant/actions/runs/50828752434) erfolgreich.
- [x] Quellstand 0.5.3 erneut lokal geprüft. 132 Python-Tests und zwei Node-Tests bestanden. Beide UI-Skripte bestehen die Syntaxprüfung. Diese Planungsänderung verändert keine Handelslogik.
- [ ] Die zusätzliche Lua-5.1-Prüfung konnte lokal wegen fehlendem lupa nicht ausgeführt werden. Kein aktueller Client-Build nachgewiesen. Frühere Referenz 1.60.1.71427. Vor dem Addon-Abgleich neu prüfen. Offen bleiben außerdem Laufzeit und Speicherbedarf auf dem M1, die frühere API-Fehlerursache ohne Originalantwort und die Kautionsrundung im Client.

## Entwicklungsverlauf bis 0.5.2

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
## Frühere Auslieferungen

[v0.3.2 Universal-Build](https://github.com/andre-fricke/goblin-quant/actions/runs/49413354019) auf macOS 15.8.3 mit Intel-Prozessor. Alle 31 Tests, ARM64-Prüfung der Mach-O-Dateien, Signaturprüfung und Starttest auf Intel bestanden. Der lokale Browsertest deckt die Übernahme eines simulierten Bestands, die zweite Strategie, den Vergleich, den Verlauf und die gespeicherte Pause ab. Mit dem Marktstand vom 14.12.2026 um 23:04 MEZ wurden je neuem Testdepot neun Positionen für 79g 99s 53c eröffnet. Diese Testwerte sind keine Verkaufsprognose.

[v0.3.1](https://github.com/andre-fricke/goblin-quant/releases/tag/v0.3.1) ist als öffentliche Apple-Silicon-ZIP veröffentlicht. Download ohne Anmeldung, Archivintegrität, SHA-256 und Paketversion geprüft. Beim Test der nächsten Release-Prüfung wurde die korrekte Version akzeptiert und eine abweichende oder ungültige Version abgelehnt.

## Historische Prüfprotokolle

Am 14.12.2026 unter Linux mit Python 3.12 getestet. Ein Live-Snapshot von 21:04:33 UTC ergab 7.409 Items, 417.658 Auktionen und 4.145.059 Einheiten. 37 Items hatten keine aktiven Angebote. Zweiter Import als Duplikat erkannt. SQLite-Integrität und Fremdschlüssel ohne Befund. Acht Offline-Tests bestanden. Bei sechs Stunden zwischen zwei Snapshots fehlen fünf Zwischenstände.

v0.3.0 unter Linux mit Python 3.12 geprüft. 19 Offline-Tests bestanden. Der gespeicherte Snapshot von 21:04:33 UTC ergab acht simulierte Käufe für 79g 56s 93c, 20g 43s 07c Restbestand und keine weiteren Käufe bei Wiederholung. Die Verkaufsszenarien wurden mit synthetischen Folgedaten getestet. Die Vorhersagequalität ist noch offen.

v0.3.1 im [Build 49406968204](https://github.com/andre-fricke/goblin-quant/actions/runs/49406968204) auf macOS 26.7.3 arm64 geprüft. Alle 25 Tests bestanden. Ad-hoc-Signatur verifiziert und das gebaute Paket mit temporärer Datenbank, Menüinitialisierung, Webressourcen und Portfolio-API gestartet. Im lokalen Chromium-Test wurden Vorschau, Suchfilter, beide Szenarien, Abbruch, Bestätigung und leere oder veraltete Daten geprüft. Standby und Neustart wurden mit simulierter Zeit und erneuter Datenbanköffnung getestet.

Offen bleiben der tatsächliche Login-Start, physischer Standby, manuelles Update mit bestehender Datenbank, Live-Netzabruf im Mac-Paket, Langzeitmessungen, ältere macOS-Versionen und der englische WoW-Client. Es liegt keine Developer-ID-Signatur oder Apple-Notarisierung vor. Der Live-Abruf erfolgte per HTTPS mit curl und der Import über die JSON-Datei. Die Abrufregeln des Datenanbieters und die Clientgrenzen aus Abschnitt 8 des Konzepts vor dem jeweiligen Schritt erneut prüfen.
