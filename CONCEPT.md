# GoblinQuant · Gesamtkonzept

## Produktziel und Abnahme · 22.12.2026

GoblinQuant soll bei ein bis zwei frei gewählten AH-Besuchen täglich mit möglichst wenigen manuellen Entscheidungen nachhaltig Gold erwirtschaften. Eine Sitzung dauert möglichst fünf bis zehn Minuten. Die Bedienung gelingt im englischen Client ohne externe Preisrechnung oder ChatGPT. Eine begründete leere Liste ist zulässig.

Erster Meilenstein ist ein belegter Wiederverkauf. Für einen Charakter, eine Variante und ein Einkaufslos führen wir von der Empfehlung über bestätigten Kauf, manuelle Abholung, Einstellen und gegebenenfalls Rückläufer bis zum abgeholten Verkaufserlös ein prüfbares Handelsbuch. Jede Menge und jede Bewegung in Kupfer muss aufgehen. Private Ware bleibt geschützt. Ein Gold- oder Taschenunterschied allein belegt keinen Handel. Unklare Vorgänge sperren die betroffene Menge bis zur Klärung. Bei fehlender eindeutiger Clientmeldung ist eine manuelle Bestätigung zulässig.

Für die erste Version genügt eine kleine Auswahl liquider Waren. Sofort nach Abholung einstellen ist die Ausgangsregel, sofern die erneute Marktprüfung es erlaubt. Sonst einen konkreten nächsten Prüfzeitpunkt und Grund nennen. Die folgende Darstellung beschreibt das gewünschte Bedienkonzept. Zeitoptimierung und V4 warten auf den Praxisnachweis.

**Erfolg messen.** Bestätigte abgeholte Nettoerlöse abzüglich anteiliger Einkaufskosten und verlorener Kautionen durch alle aktiven Handelsminuten teilen. Gebühren genau einmal abziehen. Zeit für Wege zum AH und Briefkasten, Scans, leere Besuche, Wiederholungen und Korrekturen einschließen. Offene Ware, gebundenes Gold, Rückläufer und Verluste getrennt ausweisen. Geschlossene Testbestände einschließlich aller Ausstiege bilanzieren, damit liegen gebliebene Ware das Urteil nicht verzerrt. Papierergebnisse getrennt halten.

## Erster Assistent · 0.5.16

Pro Charakter lassen sich sechs unterschiedliche Artikel mit je einem Los beobachten. Ein Klick auf Track bindet das frische Angebot mit Preis, Menge und nach Möglichkeit Entscheidungsnummer. Nur der Spieler löst Käufe, Abholungen und Einstellungen aus. Dabei zählt die gesamte bezahlte Menge. Erst eine passende Rechnung, die Veränderung des Posteingangs und der Taschen- oder Goldabgleich belegen die Abholung. Die letzte Bestätigung schreibt in das bisherige Handelsbuch. Teilmengen und unklare Zuordnungen erhalten keine automatische Gutschrift.

Das erste Zeitmodell prüft nach Abholung den günstigsten fremden Preis. Ab Zielpreis soll das ganze Los sofort für zwei Stunden eingestellt werden. Darunter wird eine erneute Prüfung nach einer Stunde oder beim nächsten Besuch vorgeschlagen. Das ist eine Heuristik. Suchergebnisse gelten höchstens 30 Sekunden. Das folgende Zielbild geht über diesen Stand hinaus.

## Einstellplan in AH und Tooltip

Der Spieler besucht das AH ein- bis zweimal täglich zu selbst gewählten Zeiten. Die erste Zeile jeder Empfehlung beantwortet zwei Fragen. Was soll ich jetzt tun? Wann soll ich die Ware einstellen oder erneut prüfen? Dieses Zielbild hat Vorrang vor früheren Planungen. Die folgenden Abschnitte zu 0.5.x beschreiben weiterhin den laufenden Papierhandel.

### Vom Marktarchiv zum Einkauf

Die Mac-App aktualisiert im Hintergrund pro Item und Variante eine Bewertung mit Datenstand, Gültigkeit, Preisverlauf, geschätztem Absatz, Risiko und möglichen Einstellfenstern. Das Addon lädt diese Daten vor dem Besuch. Es zeigt ihr Alter und einen eventuell nötigen Reload an. Die Planung setzt keine direkte Verbindung zur laufenden App voraus.

Beim Öffnen des AH prüft das Addon zuerst vorhandene Handelsware und offene Verpflichtungen. Dann durchsucht es den im Client tatsächlich prüfbaren Markt. Auch ein bewertetes Item ohne vorheriges API-Kaufsignal kann zum Kauf werden. Bei begrenzter Scanzeit priorisiert das Addon Kandidaten und zeigt die erreichte Abdeckung. Fehlende Ergebnisse gelten als ungeprüft.

Erst die aktuellen fremden Angebote, verfügbare Mengen je Preisstufe und das freie Gold nach Reserve, Kautionen und Limits ergeben die Einkaufsliste. Vor jeder Bestätigung erneut prüfen und nach Teilkäufen neu rechnen. **BUY NOW** zeigt Menge, Stückpreis, Höchstpreis, Gesamtausgabe, Risiko, erwarteten Nettogewinn und Rendite. Bereits hier steht der vollständige Einstellplan. Kauf und Einstellen bestätigt der Spieler jeweils selbst. Die Post holt er manuell ab.

### Ein Einstellplan für AH und Item-Tooltip

Beide Ansichten lesen denselben Plan je Handelsposition. Im AH stehen fällige Verkäufe vor neuen Käufen. Außerhalb des AH bleibt der Plan im normalen Item-Tooltip der Tasche sichtbar. Er nennt Aktion, Datum, Ortszeit mit Zeitzone, Menge, Ziel- und Mindestpreis je Stück, Stapelaufteilung, Auktionsdauer und nächsten Prüfzeitpunkt. Die geschätzte Zeit **bis zum Verkauf** steht getrennt vom Zeitpunkt **zum Einstellen**. Bei mehreren Einkaufslosen die Mengen getrennt ausweisen. Private Mengen bleiben geschützt.

| Situation | Anweisung und nächster Schritt |
|---|---|
| Späteres Fenster lohnt sich | **HOLD** mit Grund und konkretem Zeitfenster |
| Fenster beginnt, aktueller Scan fehlt | **CHECK AH** mit fälliger Preisprüfung |
| Ware abgeholt, Zeitfenster und aktuelle Konditionen passen | **SELL NOW** mit ausführbaren Stapeln, Preis und Laufzeit |
| Auktion läuft | **LISTED** mit Ablauf und nächster Prüfung |
| Ware zurück, neu geprüft | **RELIST** zum bisherigen Preis oder **REPRICE** mit neuem Preis |
| Haltefrist erreicht oder Verlust droht | **EXIT** mit begründeter Ausstiegsoption und erwartetem Verlust zur Bestätigung |
| Keine Kaufchance, privater Bestand oder unklare Zuordnung | **SKIP**, **PERSONAL** bzw. **REVIEW** mit Grund und gegebenenfalls Klärungsschritt |

Beispiel für dieselbe Position in beiden Ansichten, mit fiktiven Werten:

> **HOLD · List today, 22 Dec, 18:00–21:00 CET**  
> 40 × Rugged Leather · 2 stacks of 20 · 12h  
> Target 12s each · Minimum 10s 50c each · Check AH at 18:00

Beim Öffnen, Zeitwechsel, nach einem Scan und nach Bestandsänderungen den Plan aktualisieren. Ein verpasstes Fenster oder ein Preis unter der Untergrenze führt zur Neubewertung. Ohne frische, vollständige Prüfung gibt es keine Handelsfreigabe. Die Mac-Menüleiste zeigt die nächste geplante Prüfung, fällige Aktionen oder Klärungsbedarf mit Datenstand. Doppelte Hinweise unterdrücken.

### Wahl des Einstellzeitpunkts

Sofortiges Einstellen mit dem nächsten erreichbaren Besuch vergleichen. Für jede zulässige Kombination aus Fenster, Stapel und Laufzeit den erwarteten Erlös nach AH-Gebühr, Einkauf, erwarteten Kautionsverlusten und erneuten Einstellungen berechnen. Absatzchance, Restbestand und Kapitalbindung einbeziehen. Warten nur empfehlen, wenn der erwartete Vorteil das zusätzliche Risiko rechtfertigt. Bei dünner Datenlage **CHECK AH** zum nächsten geplanten Besuch mit Hinweis auf die Unsicherheit anzeigen. Keine präzise Prognose aus einzelnen Beobachtungen ableiten.

## Bestätigte Verkäufe ab 0.5.13

Das Addon speichert ein eigenes Handelsbuch in den SavedVariables je Charakter. Ein aktives Testlos, ein verifizierter Kaufbeleg, eine bestätigte vollständige Auktion und genau ein passender Verkäuferbrief bilden den ersten unterstützten Fall. Die Verkäuferpost allein identifiziert keine Auktion. Der Spieler prüft die vorgeschlagene Zuordnung. Ohne Bestätigung bleibt die Bilanz unverändert.

Der Index ist die beim Einstellen beobachtete Auktionsnummer. Weder der Betrag noch die Position im Briefkasten dient als Schlüssel. Der Vergleich vor und nach manueller Abholung erwartet den vollständigen Anhang als Wallet-Differenz und einen leeren Posteingang innerhalb von 180 Sekunden. Ein Reload beendet diese Prüfung. Nach Bestätigung zählt der Anhang abzüglich Kaufpreis und gezahlter Kaution. Die bereits im Anhang enthaltene Rückzahlung wird genau einmal berücksichtigt.

Ab 0.5.15 speichert das Handelsbuch die beim Einstellen abgezogene Kaution (`deposit`) und den im Beleg erstatteten Anteil (`refund`) separat. Bei älteren bestätigten Einträgen war die Gleichheit Voraussetzung. Eine Erstattung zwischen null und der gezahlten Kaution ist bei vollständig belegter Menge zulässig. Der Anhang muss exakt dem Verkaufspreis abzüglich ausgewiesener Gebühr zuzüglich Erstattung entsprechen. Netto zählt der bestätigte Goldzugang abzüglich Einkauf und ursprünglicher Kaution. Ein geänderter Beleg bei gleichbleibender Auszahlung sperrt die Zuordnung während der Abholung.

Die Anzeige umfasst abgeschlossene, bestätigte Einzelverkäufe. Offene Posten, Teilverkäufe, Kautionsverluste bei Rückläufern und unklare Fälle sind weiterhin getrennt zu prüfen. Aus der Summe dieser Einträge lässt sich noch keine Gesamtprofitabilität ableiten. Kein Import alter Diagnosen, keine Übertragung ins Mac-Depot.

## Installation und Diagnose ab 0.5.12

Nach einem bestätigten App-Update installiert die erste Synchronisierung mit dem verbundenen Forever-Ordner das Hauptaddon einschließlich Diagnose. Download und Installation verwenden dasselbe Paket. Die bestehende Watchlist bleibt beim Installieren erhalten und wird anschließend wie bisher synchronisiert. Die App verändert keine fremden Addon-Ordner.

Die Diagnose startet nur über `/gq probe`. Während einer Diagnosesuche wird keine zweite automatische Suche begonnen. Die letzten acht Diagnoseberichte und das Testlos gehören zum jeweiligen Charakter. Sie fließen weder in die regulären Scanexporte noch in den Papierhandel ein. Frühere Daten der separaten Probe bleiben dort. Kein automatischer Import oder Wechsel einer laufenden Testzuordnung.

## V2 und V3 über zwei Wochen · 0.5.11

Der erste gemeinsame frische automatische Marktstand definiert die erste UTC-Stunde. Zwei direkt aufeinanderfolgende Fenster umfassen jeweils 168 Stunden. Die Zwischenstände verwenden volle 24-Stunden-Blöcke. Der Test läuft bei aktiver Simulation automatisch. V2, V3 und die Adaptive-Basis zur Kalibrierung erhalten in jeder Woche jeweils 100g. Historische Marktpreise dürfen aus der Zeit vor dem Fenster stammen. Die Handelspositionen starten leer. Die Auswertung nutzt die archivierten Händlerwerte und die bis zur jeweiligen Einlesezeit verfügbaren Signale. Umbenennungen werden ab 0.5.11 protokolliert. Für frühere Daten gilt der beim Upgrade bekannte Name als Annahme.

Für die Vergleichsentscheidung müssen in beiden Wochen jeweils mindestens 90 % der Stunden vorliegen. Jede Strategie braucht über beide Wochen mindestens 30 Käufe mit abgeschlossener 72-Stunden-Frist. Die Verkaufsquoten zählen vollständige Ausstiege unter den jeweils fälligen Käufen. Die verbleibenden Kosten nach 72 Stunden berücksichtigen anteilige Verkäufe. Für den mittleren absoluten Prognosefehler zählen geschlossene fällige Fälle. Fehlende Prognosen und verfehlte Fristen werden gesondert ausgewiesen. Fehlt der Schlusskurs oder ist ein Portfoliowert unbekannt, bleibt das Urteil vorläufig.

V3 erfüllt die Papierkriterien nur bei höherem gedeckeltem Endvermögen in beiden Wochen, mindestens gleichem realisiertem Gesamtergebnis, höchstens gleich großem maximalen Rückgang in Kupfer und höchstens gleichen gesamten Restkosten nach 72 Stunden. Je Woche wird der Vergleich ohne die nach gemeinsamen Einkaufskosten größte Warengruppe wiederholt. Dieser Zusatztest ist eine Sensitivitätsanalyse. Keine Regel ändert selbstständig die AH-Liste oder löst Käufe aus.

## Lesender Strategieabgleich ab 0.5.9

Die Quelle „Adaptive V3“ nutzt die gespeicherten Käufe des letzten automatischen Marktstands. Die Vorschau nach dem simulierten Kauf kann bereits andere Artikel zeigen. Die Entscheidungsnummer verbindet GQ4 und AH2 mit dem lokalen Entscheidungsprotokoll. Markt, Zeitpunkt, Regelversion, Ziel, Limit und Menge stammen aus dieser Entscheidung. Das Papierbudget vor den Käufen ergibt sich aus dem verbliebenen Bargeld zuzüglich Kaufkosten und Kautionen abzüglich Reserve. Das Addon verwendet zusätzlich sein eigenes Budget und seine Filter. Es erhält keinen simulierten Spielerbestand.

Der vollständige Plan bleibt lokal nachvollziehbar. Höchstens 24 Positionen werden übertragen. Jeder verknüpfte Scan bewertet jede Position einmal, auch wenn sie außerhalb dieser Grenze lag. Geänderte Budgetansichten desselben Scans ersetzen einander. Das Addon behält die letzten 30 Scans. Alte AH1-Scans bleiben allgemein. Eine unbekannte Entscheidungsnummer liefert keinen V3-Nachweis. Die Marktbindung beruht auf dem konfigurierten Markt und der Bestätigung im Spiel, die reale Zuordnung ist vor Ort zu prüfen.

## Dashboard ab 0.5.8

Die Startansicht trennt das ausgewählte Papierdepot von der optionalen allgemeinen Preisprüfung im Spiel. Der Strategievergleich, die historischen Untersuchungen und die globalen Einstellungen haben eigene Ansichten. Die Navigation verändert weder die Simulation noch die Datenbank. Eine persönliche Aufgabenliste für bestätigte Transaktionen bleibt ein späterer Schritt.

## Entscheidungsgrundlage für den Wiederverkauf · 21.12.2026

Die erste vollständige Version soll einen spielerbestätigten Wiederverkauf in kurzen Sitzungen ermöglichen. Die [Roadmap](ROADMAP.md) beschreibt den Prüfweg. Für die Bewertung trennen wir drei Arten von Ergebnissen.

1. **Papierhandel** modelliert Verkäufe und Kautionen. Ein historischer Vergleich auf Daten, die zur Entwicklung beitrugen, dient der Hypothesenbildung. Für die Auswahl vergleichen wir unveränderte Strategien ab demselben Zeitpunkt mit gleichem Kapital auf späteren Daten.
2. **Preisprüfung im Spiel** misst, welcher Anteil der vorgeschlagenen Stückzahl zum erlaubten Preis und innerhalb des tatsächlichen Budgets verfügbar war. Dazu gehören die Quote der geprüften Vorschläge und die Gründe für fehlende Prüfungen. Mehrere Abfragen derselben Referenz bleiben als Wiederholungen erkennbar. Die allgemeine Watchlist von 0.5.3 ist keiner Adaptive-Variante zugeordnet.
3. **Bestätigte Transaktionen** liefern den tatsächlichen Ertrag. Nur bestätigte Nettoerlöse abzüglich der zugeordneten Einkaufskosten und tatsächlich verlorenen Kautionen zählen. Gebühren nur einmal abziehen. Gebundene Kautionen und Restbestand separat zeigen. Gewinn je aktiver Minute teilt das realisierte Ergebnis im Berichtszeitraum durch die gesamte aktive Handelszeit einschließlich ergebnisloser Sitzungen. Ohne Zeitmessung bleibt die Kennzahl unbekannt.

Ein Modellvorteil allein löst keine Spielaktion aus. Auch bei einer besseren Strategie bleiben Preisprüfung und Bestätigung beim Spieler. Die folgenden Funktionsbeschreibungen enthalten sowohl implementierte Teile als auch das Zielbild. Den jeweiligen Stand nennt die Roadmap.

## Ursachenanalyse und fester Folgezeitraum ab 0.5.7

Die erste vollständige Rangliste, die der Auswertung vorliegt, liefert die Conservative-Zeiten. Das Zeitfenster und der Berechnungszeitpunkt stammen aus dem zugehörigen Tagesvergleich. Erst nach Übereinstimmung von Besuchen, verpassten Terminen, Käufen, erneuten Postings, gedeckeltem Endvermögen, realisiertem Gewinn, verlorenen Kautionen und gebundenem Kapital wird der Nachlauf übernommen. Die laufenden Depots bleiben unverändert.

Der Beitrag eines Items summiert über alle seine Käufe das realisierte Ergebnis einschließlich Kautionsverlusten und die Wertänderung der Restmenge zum niedrigeren Preis aus Angebot und Ziel nach Gebühren. Diese Summe muss der Differenz zwischen gedeckeltem Depotwert und Startkapital entsprechen. Tageswerte zeigen die realisierte Marge am Verkaufstag und Kautionsverluste am Ablauftag in Berlin. Die Summe wird gegen den realisierten Depotgewinn geprüft.

Für dieselben Besuche werden unabhängige Kassen und Bestände der Adaptive-Varianten verwendet. Eine Übereinstimmung verlangt Artikel-ID und Kaufzeitpunkt. Die Aufschlüsselung nach Ausschlussgrund zeigt die Beiträge der zugehörigen Conservative-Käufe. Das beweist keinen kausalen Effekt eines einzelnen Filters. Beide Gegenproben starten mit 100g. Beim Ausschluss werden die stärksten positiven Artikel-IDs vor der Budgetverteilung entfernt. Die getrennte Volumenprobe rundet die halbe Verkaufskapazität auf ganze Stücke ab. Die Auswertung nennt den Anteil der simulierten Verkäufe mit verfügbarer Aufteilung des Marktvolumens. Vollständige Verkäufe zählen nur für Positionen, deren jeweilige Frist abgelaufen ist.

Die ursprünglichen Zeitpläne werden einmalig lokal festgehalten. Für die spätere Prüfung starten alle mit 100g und ohne Altpositionen. Die Handelsentscheidungen liegen strikt nach dem Festlegungszeitpunkt, ältere Kurse bleiben als damals bekannte Preishistorie nutzbar. Es werden ausschließlich bis zum jeweiligen Stichtag importierte Daten verwendet. Die Zeitfenster nach 24, 48, 72 und 168 Stunden beginnen am selben Zeitpunkt und sind keine unabhängigen Wiederholungen. Bei fehlenden Daten bleiben Ergebnisse vorläufig. Jeder Stichtag vergleicht Conservative zusätzlich um 20 Uhr und um 9 plus 20 Uhr. Der Bericht hält den letzten erreichten Stichtag fest.

## Vergleich der Besuchszeiten ab 0.5.5

Ab 0.5.6 setzt die Suche einen gespeicherten Berechnungszeitpunkt voraus. Er bestimmt, welche Importe beim täglichen Vergleich bereits vorlagen. Ein Marktzeitstempel allein reicht dafür nicht aus. Ältere Tagesvergleiche ohne diesen Wert werden vor der Suche einmal neu erstellt. Spätere Importe ändern das gewählte Fenster während des Tages nicht.

Ein Zeitplan enthält eine, zwei oder drei unterschiedliche volle Berliner Stunden pro Tag. Alle 2.324 Kombinationen nutzen dieselben bis zu 168 Stunden Markthistorie wie der tägliche Vergleich und dasselbe Anfangskapital je Strategie. Die Varianten werden nach gedeckeltem Endvermögen gereiht. Bei Gleichstand entscheiden höherer realisierter Gewinn, weniger verpasste Besuche und anschließend die frühere Stundenfolge. Die Zahl der geteilten ersten Plätze bezieht sich allein auf den Depotwert. Zeitpläne ohne Besuch oder mit unbekanntem Endwert scheiden aus. Ein besuchtes AH ohne Kauf bleibt ein gültiger Ausgang. Optimistic bleibt die Obergrenze unter der Annahme vollständiger Verkäufe.

Für den Zusatznutzen bleibt die beste kürzere Stundenfolge enthalten. Unter allen Erweiterungen mit mehr tatsächlich durchgeführten Besuchen wird die beste mit der kürzeren verglichen. Die Differenz gilt für das ganze Fenster. Die Wahl der besten Uhrzeiten erfolgt auf denselben Daten wie die Bewertung. Überlappende Tagesfenster liefern keine unabhängige Bestätigung. Vor einer Empfehlung müssen die Zeiten auf späteren Zeiträumen geprüft werden. Der Vergleich misst keine aktive Spielzeit.

Die Suche verwendet die Handelsregeln des ausführlichen Replays. Pro Marktstand und Besuch werden verfügbare Preisdaten, grundlegend geeignete Artikel und historische Schätzungen im Speicher wiederverwendet. Budgets, Bestände, Größenanpassungen und Verkäufe sind je Zeitplan unabhängig. Beim Abrechnen zusammengefasster Offline-Stunden endet ein Angebot beim Kautionsablauf und jede Beobachtung behält ihre damalige Informationsgrenze. Vor der ersten Rangliste müssen die Resultate für 20 Uhr und für 9 plus 20 Uhr mit den ausführlichen Vergleichsläufen übereinstimmen. Sonst wird die Suche abgebrochen. Der Fortschritt wird lokal in der bestehenden Nebendatenbank gespeichert. Keine zusätzlichen Marktabrufe.

## Handel zu festen Uhrzeiten ab 0.5.4

Für den Sitzungsvergleich laufen drei unabhängige Marktsimulationen mit identischem Zeitraum, Startkapital, Gebühren und historischen Kautionen. Die bisherige Variante handelt bei jedem frischen Marktstand. Die anderen Varianten erlauben Einkäufe, erstmalige Postings, erneute Postings und Preisanpassungen nur um 20 Uhr beziehungsweise um 9 und 20 Uhr Berliner Zeit. Diese Zeiten sind Vergleichswerte. Seit 0.5.5 sind manuell bis zu drei volle Stunden wählbar.

Vom ersten bis zum letzten verwendeten Marktzeitpunkt gilt je Termin der zuletzt bereits importierte Marktstand mit einem Alter unter 90 Minuten. Ein späterer Import ersetzt keinen verpassten Termin. Bei der Zeitumstellung entfällt eine nicht vorhandene Stunde, eine doppelte Stunde zählt einmal. Käufe und neue Postings tragen die tatsächliche simulierte Besuchszeit. Nur spätere Marktbeobachtungen können diese Angebote füllen. Aktive Angebote verlieren nach 24 Stunden die Kaution für die Restmenge. Während der Abwesenheit bleiben abgelaufene Bestände unangeboten. Verkaufserlöse fließen in die simulierte Bilanz, sind aber erst beim nächsten Besuch für neue Käufe nutzbar.

Die unmittelbare Abholung und das Posting zum Zielpreis sind Modellannahmen. Ein gezieltes Warten vor dem ersten Posting, Verzögerungen der Post, Dauer eines Besuchs und Preisänderungen innerhalb der Sitzung sind nicht modelliert. Die Zahl der Käufe und erneuten Postings misst Vorgänge, keine Klicks oder Minuten. Die Depotwerte bleiben Schätzungen. Ein Zeitplan ohne nutzbare Termine liefert keinen Leistungsvergleich.

## Modell für die erste Auktion ab 0.5.3

Adaptive V3 übernimmt die Mengenbegrenzung von V2 und betrachtet bis zu 30 zurückliegende, getrennte 24-Stunden-Fenster am gleichen UTC-Stundenraster. Die 23 Stunden nach dem gedachten Posting zählen, wenn mindestens zwölf Stunden mit Umsatzangabe vorliegen. Fehlende Stunden tragen keinen Absatz bei. Für Stunden ab Zielpreis gilt die konservative Volumengrenze mit halbem Gewicht für abgeleitete Umsätze bei bekannter Aufteilung. Ein bekanntes Handelshoch unter dem Ziel schließt Umsatz aus. Ein zusätzliches Fenster ohne Verkauf dämpft kleine Stichproben.

Je Fenster berechnen wir den Gewinn verkaufter Stücke nach Gebühr abzüglich der verlorenen Kaution auf die Restmenge. Restware bleibt für die Kaufentscheidung zum Einstand stehen. Der abgerundete Mittelwert in Kupfer muss positiv sein und bestimmt die Rangfolge. Die angezeigte Chance auf vollständigen Verkauf ist die geglättete Häufigkeit. Spätere Verluste durch Preisverfall und weitere Postings sind darin nicht enthalten. Für die spätere Depotbewertung gelten weiterhin die gedeckelten Kurse. Die ausgewiesenen realisierten Ergebnisse enthalten bereits verlorene Kautionen.

Erkannte englische Namen bilden Gruppen als Näherung für gemeinsame Risiken. Für jede gilt eine Obergrenze von 20 % des Startkapitals auf offene Einkaufskosten inklusive neuer Käufe. Other erhält kein gemeinsames Limit. Waylaid Crates verwendet dieselben Regeln ausschließlich für Namen mit dem Präfix „Waylaid Crate:“. Beide neuen Strategien haben unabhängige Startzeitpunkte und denselben Ausstieg wie Adaptive. Die Gruppierung ist keine gemessene Korrelation. Ergebnisse nach Kaufzeit sind deskriptiv und können durch unterschiedliche Haltedauer verzerrt sein.

Der automatische Marktvergleich arbeitet in einer isolierten Datenbank mit den zum Import bekannten Beobachtungen und historischen Händlerwerten. Kautionen werden wie im Papierhandel gebunden, anteilig freigegeben oder beim Ablauf abgezogen. Nach Pausen entstehen keine fiktiven Zwischenpostings. Der Tagesstand und die unabhängigen Einzeltests liegen in einer neuen lokalen Datei mit Endung .v3.sweep.sqlite3. Das bisherige Archiv bleibt erhalten. Bei Timeout, URLError oder HTTP 502–504 erhalten höchstens zwei Kandidaten beim nächsten Marktstand innerhalb einer Stunde einmal Vorrang. Quoten, 429-Wartezeiten und Validierung zukünftiger Zeitpunkte bleiben bestehen.

## Experiment Adaptive V2 ab 0.5.2

Die Ausgangsstrategie bleibt als Kontrolle aktiv. V2 besitzt eigene Buchungen, Kurven und einen eigenen Startzeitpunkt. Keine Position wird kopiert. Die Versionsangabe der Basis-Engine bleibt 0.4.7. Das Entscheidungsprotokoll nennt zusätzlich die V2-Version. Für die Verkäufe gelten dieselben Regeln wie bei Adaptive.

Für jede V2-Entscheidung verwenden wir maximal 96 frühere Kaufzeitpunkte von Adaptive aus 30 Tagen. Es zählen bekannte Käufe mit ursprünglicher ETA bis zwölf Stunden, deren erste 24 Stunden bereits vor dem neuen Marktstand endeten. Je Kauf zählt die Dauer bis zum vollständigen Abverkauf, höchstens 24 Stunden. Auch teilweise und unverkaufte Käufe gehen mit 24 Stunden ein. Spätere Füllungen ändern diesen Wert nicht. Marktlücken können die beobachtete Dauer verlängern.

Das Verhältnis aus Dauer und Prognose je Kauf wird auf 100 bis 300 Prozent begrenzt. Ab acht Fällen gewichten wir den Aufschlag des unteren Medians mit n/(n+8). Darunter bleibt die Schätzung unverändert. Die gerundete Prognose steuert Priorisierung und die bekannte Stundenrate begrenzt zusammen mit dem Faktor die Menge auf etwa einen Tag, mindestens ein Stück vor der normalen Rentabilitätsprüfung. Alle Grenzen sind experimentelle Annahmen.

Eine aktive Eventphase im lokalen Kalender halbiert die Höchstmenge bei fehlenden Vergleichswerten, mindestens 20 Prozent Abweichung vom Wochenmedian oder erhöhtem Kontextrisiko. Auch ohne Kalender wirkt diese Reduktion bei einem Preisreferenzwert mindestens 30 Prozent über dem Wochenmedian. Beide Hinweise zusammen reduzieren nur einmal. Die Einzelartikel-Rekonstruktion verwendet keine nachträglichen Kalenderdaten. Bei Einzeltests lernt V2 jeweils nur aus den früheren Adaptive-Entscheidungen dieses Tests.

Der lokale Archivlauf verarbeitet höchstens einen Artikel je Hintergrunddurchgang mit mindestens 24 verschiedenen UTC-Stunden mit Angebot und Absatzangabe in sieben Tagen. Die Datei neben der Marktdatenbank mit Endung .sweep.sqlite3 enthält pro UTC-Tag und Artikel eine kompakte Zusammenfassung. Die manuelle Wiedergabe und der automatische Einzeltest behalten ihr vollständiges Journal. Unbewertbare und fehlerhafte Artikel werden getrennt gezählt. Ergebnisse werden erst nach dem Durchlauf sichtbar und steuern keine Käufe. Der private Bericht übernimmt den Tagesstand bei der nächsten Synchronisation oder bei Abschluss. Ein Kalendertag kann je nach Abrufzeit unterschiedliche Endzeitpunkte enthalten.

## Kennzahlen und privater Export ab 0.5.1

Für die drei Vergleichsdepots teilen wir das realisierte Ergebnis nach Kautionsverlusten in Kupfer durch die Summe der Goldstunden. Jede Teilmenge bindet ihren Einkaufspreis ab Kauf bis zum simulierten Verkauf oder zum letzten verarbeiteten Marktstand. Kautionen zählen nicht zum Einkaufskapital. Die Berechnung verwendet Kupfer und Millisekunden. Erst die Anzeige rundet. Ohne Bindungszeit fehlt die Kennzahl. Sie berücksichtigt bisher keine Wertverluste offener Ware.

Für Adaptive werden die ursprüngliche Prognose und der letzte simulierte Teilverkauf je Kauf der vergangenen 30 Tage zusammengeführt. Mittelwerte und mittlere absolute Abweichung beziehen sich auf abgeschlossene Käufe mit Prognose. Offene überfällige Positionen werden separat mit Restkapital ausgewiesen. Die Bestände ab 24, 48 und 72 Stunden überschneiden sich. Maßgeblich ist der Marktzeitpunkt, auch wenn ein Import erst später läuft.

Der bestehende private Bericht ergänzt bis zu 24 automatische Itemstudien und acht Detailfehler aus den letzten 24 Marktstunden. Ein neues Studienergebnis oder ein Fehler kann denselben Marktstand erneut synchronisieren. Der Inhaltsvergleich vermeidet identische Uploads. Der Bericht enthält weder das lokale Replay-Journal noch manuelle Backtests oder API-Antworten.

## Bewertung und Modellprüfung für 0.5.0

Der Vergleich im Dashboard und der Textbericht ergänzen zwei Szenarien. Capped equity addiert Bargeld, gebundene Kautionen und je verbleibendem Stück den kleineren Preis aus Angebot und aktuellem Verkaufsziel nach der abgerundeten Nettoauszahlung. Vendor exit unterstellt Abbruch aller Auktionen, Verlust der gebundenen Kautionen und Verkauf beim Händler zum gespeicherten Wert. Fehlende Preise ergeben n/a, ein Händlerwert von null ist gültig. Keines der Szenarien garantiert einen Verkauf. Kurven und offenes Ergebnis bleiben zum Angebotspreis bewertet. Die Bewertung fließt nicht in Kaufentscheidungen ein.

Die Adaptive-Auswertung berücksichtigt Käufe aus 30 Tagen bis zum letzten verarbeiteten Marktstand. Je Horizont zählen nur ausreichend alte Positionen. Vollständige Rückflüsse des eingesetzten Kapitals laut paper_fills markieren den Zeitpunkt des letzten Teilverkaufs. Offene Restmengen bleiben im Nenner. Pausen und Lücken können die Quote drücken. Die Itemanalyse modelliert getrennt davon vollständige Zeitblöcke zu einem konstanten Zielpreis und einer frei wählbaren Menge. Mindestens drei lückenlose Blöcke je Horizont sind erforderlich. Die Hälfte aller Blöcke muss einen vollständigen Verkauf erreichen, bevor eine Mediandauer erscheint. Es handelt sich um historische Häufigkeiten unter Modellannahmen.

Ab zwölf vorherigen Preisen warnt Item P&L ab dem Doppelten des 24-Stunden-Medians. Bei aktivem Kalenderereignis vergleichen wir die Mediane der Tagesmediane innerhalb und außerhalb der Eventfenster der letzten 30 Tage. Ab drei UTC-Tagen je Gruppe und 25 Prozent Abweichung erscheint ein Hinweis. Das sind Prüfhinweise. Ein Preiseingriff oder ein ursächlicher Saisoneffekt ist damit nicht belegt.

Je frischem Marktstand mit aktiver Simulation läuft für den ersten erfolgreich aktualisierten Artikel mit mindestens 24 Detailstunden ein lokaler Rückblick über höchstens sieben Tage. Das Protokoll und die kompakte Auswertung liegen in der separaten Replay-Datenbank. Einzeltitel werden rekonstruiert, ohne historische Kautionen. Die marktweite Wiedergabe berücksichtigt nur zum damaligen Import bekannte Detail-, Kalender-, Stunden- und Tagesdaten. Keine nachgeholten Käufe. Der nächste reguläre Detailabruf bemisst sein Zeitfenster ab der letzten gespeicherten Stunde. Fehlende historische Marktübersichten bleiben als Lücken sichtbar.

## Kautionen im Paper Trading ab v0.4.7

Alle fünf Portfolios verwenden je Kauf eine simulierte 24-Stunden-Auktion. Grundlage sind [Forever-Messungen](https://maxdps.com/forever/auction-house) und der archivierte [Händlerwert](https://auctionhouse.tk.gg/data/) aus items[].sell in Kupfer. Kaution je Angebot = max(1, Händlerwert × Menge × 3 div 5). Null ist ein gültiger Händlerwert. Ohne Wert entfällt ein neuer Kauf. Die Gebühr von 5 % bleibt vorsichtig je Stück aufgerundet.

Kauf und Kaution müssen gemeinsam ins freie Budget passen. Bei Teilverkauf wird die Differenz zur Kaution der Restmenge erstattet. Das ist eine Modellannahme. Beim letzten Stück wird der Rest erstattet. Ohne Verkauf verfällt nach 24 Stunden nur die noch gebundene Kaution. Der erste folgende Marktstand ermöglicht ein neues Angebot zum ursprünglichen Händlerwert. Keine fiktiven Wiederholungen in Datenlücken und keine Füllung zum Zeitpunkt des Einstellens. Adaptive passt den Preis beim erneuten Einstellen an. Die übrigen Strategien beenden das erneute Einstellen nach 72 Stunden. Ohne Geld über der Reserve wartet die Position und kann bis zur nächsten Finanzierung keinen Umsatz erzeugen.

Die additive Tabelle paper_deposits erfasst Händlerwert, Einstellzeit, gebundene und verlorene Kautionen je Position. Alte Positionen beginnen ab dem nächsten frischen Lauf ohne Nachbelastung. Cash + Waren zum Einstand + gebundene Kaution = Startkapital + realisiertes Ergebnis. Der Export weist Verluste getrennt aus. Entscheidungen enthalten Version, Modell, Kautionen und Erstattungen. Replay bleibt beim eigenen Szenariowert. Für Vergleiche über das Update hinweg den Modellwechsel beachten.

## Marktdatenarchitektur ab v0.4.6 · 15.12.2026

Diese Fassung ersetzt für Marktanalyse und Simulation die älteren Vorgaben zur lokalen Anlaufzeit. Der englische Forever-Client und der Markt EU PvP Horde bleiben der einzige Geltungsbereich. Die [Anbieterdokumentation](https://auctionhouse.tk.gg/data/) und echte Antworten für `eu-2-113` wurden am 15.12.2026 geprüft. Gruppe 1, Haus 113, Horde, EU und Ruleset-ID 2 werden geprüft. Das Feld ruleset_name allein ist ungeeignet.

### Quellenwahl und Messung

| Quelle | Entscheidung |
|---|---|
| [/api/m/eu-2-113](https://auctionhouse.tk.gg/api/m/eu-2-113) | Live geprüft. 7.451 Items und 413.517 Auktionen um 21:04:29 UTC. Ein Abruf pro Stunde. Aktuelle Tiefe, Preise, Volumen, Umsatz, Bestandsbewegungen, letzte Verkäufe und 24 Stunden s/v. |
| [/api/m/eu-2-113/item/6889?hours=720](https://auctionhouse.tk.gg/api/m/eu-2-113/item/6889?hours=720) | Live geprüft. 714 Stunden und 32 Tageskerzen, davon 31 abgeschlossene UTC-Tage. 14 Stundenfelder, 60 Preisstufen und 200 abgeleitete Trades in der Stichprobe. Kein Anspruch auf lückenlose 720 Stunden. |
| Tageshistorie | Die API bewahrt Tageskerzen laut Dokumentation dauerhaft auf. Das tatsächliche Anfangsdatum hängt vom Item ab. Die App archiviert auch Zwischenstände, jeweils mit Kenntniszeitpunkt. |
| Markets, CSV, andere Häuser, Rezepte | Dokumentation geprüft. Für diesen Markt keine zusätzliche Abfrage nötig. CSV dupliziert JSON, andere Häuser werden nicht übernommen und Rezepte gehören zum späteren Berufsmodul. |
| WebSocket /api/live | Laut Dokumentation Benachrichtigung für neue Snapshots aller Häuser. Keine zusätzliche Historie. Kein dauerhaft offener Socket für einen einzelnen stündlichen Import. |

### Ablauf und Grenzen

1. Der stündliche Überblick startet die Bewertung direkt. Für Adaptive bleiben mindestens zwölf brauchbare Stunden der Preisreihe und sechs Preise in den vorigen acht Stunden erforderlich. Bereits die erste Antwort kann beides enthalten. Ein fehlender Preis, eine unbekannte Verkaufsmenge und ein beobachteter Nullabsatz bleiben unterscheidbar. Keine Interpolation. Ab 90 Minuten keine neuen simulierten Käufe. Der Ausfall einer Detailabfrage blockiert den Überblick nicht.
2. Auf das marktweite Screening folgen bis zu sechs vorrangige Watchlist-Items, offene Bestände und weitere Kandidaten. Höchstens 32 automatische Queue-Einträge je Stand. Ein expliziter Wunsch aus der Analyse hat Vorrang. Pro Prozess eine laufende Detailabfrage, vorab persistierte Reservierung, mindestens 60 Sekunden Abstand und höchstens zwölf Versuche im rollenden Stundenfenster. Das sind eigene Lastgrenzen. Der Anbieter fordert maximal einen Markt-Poll pro Stunde und serielle Itemabfragen. HTTP 429 sperrt weitere Abrufe mindestens eine Stunde und berücksichtigt längeres Retry-After. Sonstige Detailfehler pausieren die Queue fünf Minuten. Bei neuer Übersicht wird neu priorisiert.
3. Pro Item zunächst bis zu 720 Stunden, danach frühestens nach sechs Stunden das fehlende Zeitfenster bis höchstens 720 Stunden. Die API hat kein frei adressierbares historisches Startdatum. Sie liefert Kerzen, Trades und Buch auch bei kurzen Zeitfenstern mit. Keine wiederholten Abrufe für einzelne fehlende Anbieter-Stunden. Ein längerer Ausfall kann unvermeidliche Lücken hinterlassen. Das Archiv löscht keine älteren Stunden. Eine nachgeladene Stunde ist kein zusätzlicher Markt-Poll und löst keine nachträgliche Buchung aus.
4. Eine neue Detailantwort verbessert die Analyse sofort und wird bei der nächsten Entscheidung berücksichtigt. Der Watchlist-Export für das Spiel wird je neuem Marktstand erzeugt. Laufende Sitzungen übernehmen Änderungen erst bei Login oder Reload. Das Addon wiederholt eine abgelaufene Einzelabfrage höchstens einmal nach 1,5 Sekunden, falls noch Zeit bleibt. Der private AH-Bericht ergänzt Itemnamen und prozentuale Live-Abweichungen.

### Datenmodell

Bestehende Snapshots, Quotes, Signale, Depots, Fills, Verlauf und Einstellungen bleiben in derselben Datei. Der Mac-Updater sichert die Datenbank vor dem Austausch. Die Migration ergänzt Tabellen und Indizes idempotent. Der Import schreibt Überblick, Signale und Ergänzungen in einer Transaktion. `overview_data` hält zusätzliche Markt- und Handelsfelder komprimiert. `hourly_seed` sichert relative Stunden aus s/v für fehlende Slots. Das Zeitraster ist eine Zuordnung zur UTC-Stunde, kein exakter Zeitpunkt einer früheren Auktion. `hourly_detail` enthält exakte Zeitpunkte, Tiefe, Preisstufen, Bestände, Flüsse und sure. `detail_fetch` speichert pro Item und Quellstand komprimiert Marktmetadaten, Methode, Buch und Trades. `candles` versioniert geänderte Tageskerzen. Widersprüchliche exakte Detailstunden werden abgewiesen. Die Anzeige priorisiert eigene vollständige Snapshots, dann Detailstunden und dann relative Slots. Übereinstimmende Daten können die Absatzaufteilung ergänzen. `history_queue` und `history_control` halten Versuche und Sperrzeiten über Neustarts. Kein externer Datenbankdienst.

### Entscheidungen und Modellgrenzen

Adaptive v0.4.6 bewertet kurze Preisrückgänge, Quartilsabstand der letzten acht Stunden, 24-Stunden-Trend gegenüber der vorigen Woche und die Mediane von sieben und 30 Tagen bei mindestens 75 % Belegung und ausreichender Spannweite. Bis zu 365 abgeschlossene Tageskerzen ergänzen die Risikoprüfung ab 30 Tageswerten. Starke Abweichungen, unbekannte Ziel-Liquidität und dünne Reihen begrenzen das Budget. Bei unbekannter Rate höchstens 20 Stück. Bei mindestens 24 vergleichbaren Stunden und positiver Rate gilt zusätzlich ein Mengenlimit auf 72 Stunden modellierten Absatz. Rangfolge nach Nettogewinn, geglätteter Häufigkeit passender Stunden, Preisstreuung und geschätzter Bindungsdauer. Die Heuristik ist keine kalibrierte Verkaufswahrscheinlichkeit.

Berlin-Zeit für Wochenstunden und Werktag/Wochenende. Es zählen mindestens drei getrennte Tage pro Vergleichsgruppe. Optionaler lokaler Kalender für Raid-, Reset- und Eventfenster, versioniert ab Erfassung. Wenn der Zielpreis mehr als 15 % über einem passenden Gruppenmedian liegt, reduziert Adaptive Positionslimit und Priorität. Fehlende Termine haben keinen Einfluss. Keine fest angenommenen Spieltermine. Die ältere Anbieter-Methode kann Absatz überschätzen. Die Methode wird mitgespeichert. Ohne ausgewiesenes sure bleibt die Aufteilung unbekannt.

Die API leitet Verkäufe aus Bestandsänderungen ab. Auch der als bestätigt klassifizierte Anteil sure ist kein persönlicher Verkaufsbeleg. Bei verfügbarer Aufteilung gewichten Conservative und Adaptive den verbleibenden geschätzten Anteil halb. Die Teilfüllung ist auf 10 % des so gewichteten Volumens begrenzt. Ein bekanntes Handelshoch unter dem Ziel sperrt diese Füllung. Ohne passende Detaildaten gilt weiterhin die grobe Schätzung aus Angebotspreis und Volumen. Optimistic bleibt die vollständige Füllung am Ziel als Vergleich. Bis v0.4.6 galten 5 % Gebühr und null angesetzte Depositverluste. Im Backtest ist ein Stresswert in Kupfer je unverkaufter Einheit und vollem 24-Stunden-Intervall während der modellierten Laufzeit einstellbar. Nach 72 Stunden gehen die unveränderten Vergleichsstrategien in REVIEW. Adaptive kann das Ziel ab 24 Stunden senken und ab 72 Stunden Verluste zulassen.

### Reproduzierbarkeit

`decisions` protokolliert ab dieser Version bei jeder Buchungsrunde Strategie, Engine, Zeitpunkte, Parameter, gewählte Angebote mit Merkmalen, aggregierte Ablehnungsgründe, Erlöse und Bestand. Ältere Gründe bleiben unbekannt. Die laufende Auswertung vergleicht geschätzte Abverkaufsdauer mit simulierten vollständigen Ausstiegen über maximal 30 Tage. Der Zeitraum der Anwendersimulation ist frei.

- Markt-Replay verwendet nur zum jeweiligen Import verfügbare, frische Marktstände. Zeitlich später bekannt gewordene Detaildaten sind gesperrt. Keine zukünftigen Tagesabschlüsse. Ein späterer Import ändert zurückliegende simulierte Entscheidungen nicht.
- Item-Replay rekonstruiert aus archivierten API-Stunden jeweils bis dahin bekannte 24-Stunden-Signale. Der Marktzeitpunkt dient als hypothetische Verfügbarkeit. Keine heutige Markttiefe, kein heutiges Orderbuch, keine Kerzen der Zukunft. Die Auswahl eines heute interessanten Items führt zu Selektionsverzerrung. Das Ergebnis gilt ausschließlich für dieses Item. Fehlende Stunden, unvollständige Anfangsfenster und der unbekannte Zeitpunkt historischer Revisionen begrenzen die Aussagekraft.
- Alle drei Strategien laufen im Speicher mit demselben Zeitfenster, 100g und 20g Reserve. Die Quelldatenbank ist schreibgeschützt. Ein separates lokales Replay-Journal speichert deduplizierte, komprimierte Parameter, Zeitleiste und Entscheidungsprotokolle unter einer SHA-256-Kennung. Neue Strategien können auf dieselben Eingaben angewandt werden. Kein automatisches Training auf späteren Testergebnissen.


Stand 15.12.2026 · v0.4.2 · Lokaler Import, Analyse, Paper Trading und Mac-Oberfläche

## 1. Ziel und Rahmen

GoblinQuant soll in kurzen Sitzungen konkrete Antworten geben. Was lohnt sich jetzt, wie viel darf ich ausgeben, was tue ich nach der Abholung und wie viel Gold habe ich tatsächlich verdient? Ziel sind 5 bis 10 Minuten eigener Aufwand pro Sitzung. Die tatsächliche Dauer wird gemessen.

- Ausschließlich WoW Forever auf dem aktuellen Patch. Ausgangsmarkt EU PvP Horde. Fraktionen, Regelsets und neutrale Märkte bleiben getrennt.
- Englischer Client, englische Oberfläche und englischer Code. Deutsche Projektdokumentation. Addon GoblinQuant, Befehl /gq.
- Bestätigte Vorgaben sind 100g Startkapital, lokale Ausführung auf dem MacBook M1, optionale spätere Cloud-Migration, manuelle Postabholung und auswählbare Berufe mit Rängen.
- In der ersten vollständigen Version steht der Wiederverkauf im Mittelpunkt. Spätere Module nutzen dieselben Bestände und Kosten. Kein laufendes LLM erforderlich.
- Der Wunsch nach optionalem Auto Purchase bleibt dokumentiert. Geplant ist Quick Buy mit bewusster Bestätigung pro Transaktion. Keine simulierten Eingaben oder unbeaufsichtigten Käufe. Batch Posting bereitet die gesamte Liste vor. Die vom Client verlangten Eingaben bleiben beim Spieler.

## 2. Ein kompletter Handelsdurchlauf

1. Das Dashboard zeigt den Zeitpunkt des letzten Marktsnapshots, fehlende Daten, freies Gold, reservierte Beträge und offene Positionen. Bei unzureichender Datenlage zeigt es den Grund für die leere Liste.
2. Beim AH-Besuch sortiert das Addon live geprüfte Vorschläge nach erwartetem Nettogewinn, Absatzwahrscheinlichkeit und Kapitalbindung. Jede Zeile enthält Item, Variante, Stückzahl, Höchstpreis pro Stück, Gesamtausgabe, Zielpreis, Zeithorizont, geschätzten Gewinn, ROI und Begründung.
3. Am AH prüft das Addon alle benötigten Preisstufen und den Bestand erneut. Quick Buy bereitet die Menge vor. Preisänderungen, fehlende Angebote oder abgelaufene Daten stoppen die Freigabe. Teilkäufe werden nur in tatsächlich bestätigter Höhe verbucht.
4. Der Spieler leert den Briefkasten selbst. Das Action Center ordnet erhaltene Mengen den offenen Käufen zu. Bei unklarer Zuordnung fragt es nach. Bereits vorhandene, selbst gefarmte und private Bestände bleiben geschützt.
5. Das Action Center zeigt die nächste konkrete Handlung. Bei geänderten Preisen wird die beste zulässige Verwendung neu berechnet. Bereits eingeplante Mengen dürfen nicht doppelt verwendet werden.
6. Sell Queue bündelt verkaufsbereite Positionen. Vor jedem Post werden Preis, verfügbare Menge, Konkurrenz, Dauer, Deposit und Mindestmarge erneut geprüft. Übersprungene Zeilen behalten ihren Grund. Nach Abbruch lässt sich die Liste fortsetzen.
7. Bestätigte Verkäufe, Rückläufer und Kosten werden abgeglichen. Nur zugeordnete Erlöse zählen als realisiert. Unklare Vorgänge bleiben zur Prüfung offen.

| Aktion | Was der Spieler sieht |
|---|---|
| SELL | Menge, Zielpreis pro Stück, Preisuntergrenze, Dauer und erwarteter Nettogewinn |
| HOLD | Auslöser, Zeitpunkt der nächsten Prüfung und spätester Prüftermin |
| SEND | Empfänger, Menge, Grund und nächster Verarbeitungsschritt |
| CRAFT | Charakter, Rezept, Anzahl, vorhandene und fehlende Zutaten, Ergebnis und Marge |
| DISENCHANT | Charakter, Gegenstand, erwartete Materialwerte und Unsicherheit |
| VENDOR | Menge, bestätigter NPC-Wert und Vergleich zum AH |
| REVIEW | Unklare Zuordnung, veraltete Daten oder drohender Verlust mit konkretem Grund |

Beispiel mit fiktiven Preisen und einer angenommenen Gebühr von 5 %. Von 40 Einheiten zu je 42s werden 25 zu je 65s verkauft. Der Einkauf kostet insgesamt 16g 80s. Auf den verkauften Teil entfallen 10g 50s Einkaufskosten und 15g 43s 75c Nettoerlös. Der realisierte Gewinn beträgt 4g 93s 75c vor weiteren Kosten. Die übrigen 15 Einheiten bleiben mit 6g 30s Einstand im Bestand. Dieses Beispiel dient als Abnahmetest.

## 3. Budget und Schutzregeln

Der Spieler weist 100g als Startkapital zu. Die übrigen Werte sind anpassbare Startvorschläge.

| Einstellung | Startwert |
|---|---:|
| Goldreserve | 20g |
| Anfänglich einsetzbar | 80g |
| Maximale Bindung pro Itemtyp über alle Charaktere | 10g |
| Mindestgewinn pro Position | 30s |
| Mindest-ROI nach Kosten | 20 % |
| Geplante Haltedauer | bis 72 Stunden |
| Reinvestition realisierter Gewinne | 100 % |
| Spekulation und seltene BoEs | aus |

Freier Kaufbetrag ist das Minimum aus verfügbarem Bargeld nach Reserve und offenen Zusagen, verbleibendem Handelsbudget und verbleibendem Itemlimit. Deposits binden bis zur Rückzahlung Gold. Offene Käufe, Post und aktive Auktionen werden jeweils nur einmal berücksichtigt. Negative Restbeträge ergeben null. Kein automatischer Verkauf unter Einstand nach Ablauf der Haltedauer.

Spätere wählbare Profile ersetzen die individuellen Grenzen erst nach Vorschau und Bestätigung.

| Profil | Mindest-ROI | Gesamtlimit | Pro Item | Horizont |
|---|---:|---:|---:|---:|
| Conservative | 30 % | 50 % | 3 % | 2 Tage |
| Balanced | 20 % | 70 % | 5 % | 5 Tage |
| Aggressive | 10 % | 90 % | 10 % | 14 Tage |

Kaufstopps gelten bei alten oder falschen Marktdaten, unplausiblen Preissprüngen, geringer Liquidität, zu hohem Bestand, wiederholten Rückläufern oder erreichtem Tagesverlustlimit. Schwellen werden im Paper Trading kalibriert. Eine neue Installation startet im Simulationsmodus.

## 4. Preisfindung und Strategien

Alle Geldbeträge intern in ganzen Kupferstücken speichern. Stück- und Gesamtpreis strikt trennen. Kosten für die geplante Menge aus allen benötigten Angeboten aufsummieren. Ein einzelnes billiges Stück bestimmt nie den Preis der gesamten Menge.

- Preisbasis aus robusten Medianen über 7, 14 und 30 Tage, 24-Stunden-Trend, Streuung, Markttiefe, Wochentag und Uhrzeit. Fehlende Historie und geringe Stichproben offen anzeigen. Die Vermutung über günstige Sonntage separat auswerten.
- Absatz aus Marktdaten schätzen und mit eigenen bestätigten Verkäufen abgleichen. Verschwundene Angebote können abgelaufen oder abgebrochen sein. Keine garantierten Verkäufe aus Snapshots ableiten.
- Erwarteter Gewinn = vorsichtig geschätzter Verkaufserlös abzüglich AH-Gebühr, Einkauf, zusätzlicher Verarbeitungskosten und erwarteter verlorener Deposits. Rückerstattete Deposits verursachen keinen Verlust. Gebühren, Rundung und Dauer am aktuellen Client prüfen.
- ROI = erwarteter Gewinn geteilt durch eingesetztes Kapital. Bei fehlender Kostenbasis keinen ROI ausweisen. Als Alternative zum Crafting immer den Nettoverkauf der Zutaten berücksichtigen.
- Mengen nach Budget, Konkurrenz, Preisstufen, bestehendem Bestand und realistischem Absatz begrenzen. Bei gleichem Gewinn kürzere Bindung und weniger Charakterwechsel bevorzugen.

Einzeln schaltbare Strategien sind direkter Wiederverkauf, kurzfristiges Sniping am geöffneten AH, zeitversetzter Verkauf, Einkauf unter verifiziertem NPC-Wert, Alchemy, Disenchanting, Tailoring, weitere Berufe, Materialumwandlung und optional Spekulation. Unsichere Daten führen zu REVIEW.

### Modell in v0.3.0

Die erste Simulation beschränkt sich auf Commodities. Quelle sind die [Felder des Marktüberblicks](https://auctionhouse.tk.gg/data/). Die Preisreihe s muss 24 Einträge enthalten und mit dem aktuellen ask enden. Aus den vorherigen 23 Stunden werden mindestens zwölf positive Preise benötigt. Das Ziel ist der kleinere Wert aus unterem historischem Median und aktuellem gewichteten Angebotsmedian. Das ist eine kurzfristige Heuristik. Längere Zeitfenster und Wochentagseffekte folgen später.

Die Menge ist begrenzt durch depth5, 10 % des geschätzten Tagesabsatzes, 10g je Item und freies Kapital nach 20g Reserve. Pro Item bleibt maximal eine Position offen. Ohne zweite Preisstufe im 5-Prozent-Bereich gilt ask, sonst wird die gesamte Menge mit maximal 105 % von ask in ganzen Kupferstücken kalkuliert. Fehlende Tiefe, alte Daten und Ziele über dem Doppelten des kalkulierten Preises sperren den Kauf.

Pro Stück werden vorläufig 5 % Gebühr aufgerundet. Verlorene Deposits, Wartezeiten und Preisänderungen bei der Ausführung bleiben unberücksichtigt. Ausreichend sind mindestens 30s Gewinn und 20 % ROI. Sortiert wird nach möglichem Nettogewinn, dann ROI und Item-ID. Die Menge wird mit dem jeweils verbleibenden Budget erneut berechnet. Das Verfahren garantiert kein mathematisch optimales Portfolio.

Beide Testdepots sind getrennt. Nur spätere Snapshots bis einschließlich Stunde 72 mit ask mindestens auf Zielniveau lösen simulierte Verkäufe zum Zielpreis aus. Konservativ werden höchstens 10 % des geschätzten Absatzes der aktuellen Stunde aus v angenommen, abgerundet auf ganze Stücke. Optimistisch wird der gesamte Rest verkauft. Nachträgliche Daten vor dem letzten verarbeiteten Zeitpunkt ändern bereits abgerechnete Verkäufe nicht. Nach Ablauf bleibt Restware zum Einstand gebunden und erscheint unter REVIEW. Es gibt noch keine manuelle Auflösung. Der ausgewiesene Gewinn berücksichtigt nur verkaufte Mengen. Für tatsächlich verfügbare Preise und abweichende Mengen ist später eine Ingame-Prüfung nötig.

## 5. Charaktere und Berufe

Jeder Charakter hat frei wählbare Berufe mit Aktivschalter, Rang, exaktem Skill, bekannten Rezepten, Spezialisierungen, Cooldowns und letztem Abgleich. Manuelle Pflege zuerst, automatische Erkennung nach Prüfung der Client-API. Unbekannt und nicht gelernt bleiben unterscheidbar.

| Englischer Rang | Skillobergrenze |
|---|---:|
| None | – |
| Apprentice | 75 |
| Journeyman | 150 |
| Expert | 225 |
| Artisan | 300 |

Der Rang begrenzt den Skill. Der Skill allein bestimmt weder Rang noch Rezeptkenntnis. Beispiel für die Einrichtung ist ein Druid mit Alchemy 300/300 und Herbalism. Ein Priest ist für Enchanting und Tailoring vorgesehen. Der Hunter ist für Leatherworking und Skinning vorgesehen. Keine unbekannten Skills vorbelegen. Ein Bankcharakter ist optional.

Produktionsketten vergleichen direkten Verkauf, Verarbeitung und Entzauberung. Beispiel als Prüfkandidat ist Runecloth kaufen, auf dem passenden Charakter verarbeiten, ein geeignetes Ergebnis entzaubern und Materialien verkaufen. Jeder Schritt erfordert bestätigte Rezepte, Skills, Handelbarkeit und verfügbare Mengen. Zufällige Ergebnisse erhalten eine Bandbreite. Fehlende Rezepte mit Beschaffungskosten und geschätzter Amortisationsmenge separat anzeigen. Charakterwechsel, Versandkosten und Aufwand einbeziehen.

## 6. Architektur und Datenfluss

| Baustein | Verantwortung |
|---|---|
Die Marktanalyse läuft mit `GoblinQuant.app` allein. Das separate Lua-Addon ermöglicht ab v0.4 den manuellen Preisabgleich. Es entstehen keine laufenden Hostingkosten. Python, SQLite und alle benötigten Bibliotheken werden mitgeliefert. Docker, PostgreSQL, ein separater Companion und ein AWS-Konto entfallen.

| Baustein | Verantwortung |
|---|---|
| GoblinQuant.app für Apple Silicon | Menüleisten-Icon, optionaler Start beim Login, Importstatus, Dashboard öffnen und App beenden |
| Integrierter Python-Dienst | Zeitsteuerung, Import, Bewertung, Budget und lokale API über den eingebauten Python-HTTP-Server |
| SQLite | Historie, Handelsbuch und Konfiguration im Nutzerverzeichnis außerhalb des App-Pakets. Vor Migrationen sichern und Wiederherstellung testen |
| Lokales Web-Dashboard | Empfehlungen, Simulation und Auswertung im vorhandenen Browser. Nur an Loopback binden |
| Geplante Addon-Verwaltung | Installation und Aktualisierung nach Bestätigung des WoW-Verzeichnisses, Datenaustausch |
| Lua-Addon | Marktprüfung am AH, Quick Buy, Action Center und Sell Queue |

### Dashboard und Freigabe in v0.3.1

Die Menüleiste öffnet ein englisches Dashboard im Standardbrowser. Der Server lauscht nur auf 127.0.0.1, standardmäßig auf Port 50701. Ein Portwechsel erfolgt nach erfolgreicher Bindung über das GQ-Menü. Die App speichert die Auswahl in den Benutzereinstellungen. Bei Startkonflikten bleiben Importe und Simulation aktiv, bis das Dashboard wieder auf einem freien Port bereitsteht. Er prüft Host, bei schreibenden Aktionen zusätzlich Origin und eine eigene Anfragekennung. Das Dashboard lädt keine externen Skripte oder Schriften. Die Vorschau wird bei sichtbarem Tab alle 15 Sekunden lokal erneuert. Das ist unabhängig vom stündlichen externen Import.

Die Vorschau enthält auch erwartete Positionsänderungen. Das aktive Depot und der vollständige Vorschlag gehen in eine Prüfsumme ein. Beim Speichern wird die Berechnung innerhalb der Datenbanktransaktion erneut geprüft. Bei Abweichung ist eine neue Bestätigung erforderlich. Der Suchfilter ändert nur die Anzeige. Seit v0.3.2 ist die automatische Simulation für beide Depots standardmäßig aktiv. Die manuelle Bestätigung bleibt im pausierten Modus verfügbar. Der Import und der Start der App lösen die Verarbeitung aus. Nur ein frischer Snapshot wird verarbeitet. Ein gemeinsamer SQLite-Vorgang schreibt für alle Szenarien die Positionen, Verkäufe und den Verlaufsstand. Ein Fehler verwirft alle Ergebnisse. Bei Wiederholung verhindert der gespeicherte Quellzeitpunkt doppelte Buchungen. Der Hintergrundprozess benötigt kein geöffnetes Dashboard. Pausen überdauern einen Neustart. Das Verfahren betrifft ausschließlich die lokalen Simulationen.

### Copy Report

Das Dashboard und der Menüleisteneintrag erzeugen denselben englischen Text aus einer schreibgeschützten SQLite-Transaktion. Der Bericht enthält die gespeicherten Bestände aller Depots, alle Einkaufslose mit aggregierten Teilverkäufen, den letzten Angebotspreis, bis zu 200 aktuelle automatische Läufe pro Depot und die geschätzte Gesamtzahl fehlender Stunden mit den letzten zehn Lücken. Einzelne Verkaufszeitpunkte pro Item lassen sich aus den bisherigen Daten nicht zuverlässig rekonstruieren. Keine Vorschau, lokalen Pfade oder Logs exportieren. Ausschließlich in die Zwischenablage kopieren.

### Aktualisierungen über die Menüleiste

Die App fragt beim Start, täglich während der Laufzeit und auf Wunsch das neueste stabile Release aus andre-fricke/goblin-quant ab. Der Nutzer bestätigt den Download und Neustart. Das Paket muss zur Versionsnummer, Bundle-ID, ausführbaren Datei, Größe, GitHub-Asset-Prüfsumme und SHA256SUMS.txt passen. Die Quelle ist das GitHub-Repository. Prüfsumme und Paket stammen aus derselben Vertrauensquelle. Bis 0.5.9 ist die Signatur ad hoc. Ab 0.5.10 bindet die Signatur die App-ID und das dauerhaft verwendete eigene Zertifikat aneinander. Der erste Übergang vertraut weiterhin dem GitHub-Release. Danach prüft der Updater das Zertifikat anhand der installierten App vor dem Start des Kandidaten und lehnt den Rückfall auf eine Ad-hoc-Signatur ab. Der private Signierschlüssel liegt als GitHub Actions Secret vor. Nur der separate Signierjob erhält ihn. Ein Eintrag in die systemweite Vertrauensliste ist nicht erforderlich. Der GitHub-Sync-Token bleibt im Anmeldeschlüsselbund.

Seit 0.5.14 kapselt eine unveränderte, separat signierte Komponente innerhalb der App den Zugriff auf den bisherigen Sync-Eintrag. Der Aufrufer prüft Kennung und Zertifikat der Komponente. Diese prüft Pfad und Signatur des laufenden Elternprozesses. Nur kurzlebige Pipes transportieren das Token. Kein Rückgriff auf Klartextdateien oder direkten Zugriff der Haupt-App. Bei normalen Updates bleibt die signierte Komponente bytegleich. Die Prüfung mit temporärem Schlüsselbund ersetzt nicht den Test auf dem Nutzergerät.

In einem privaten temporären Ordner auf demselben Volume prüft die App Archivpfade, Signatur und Startfähigkeit mit einer Testdatenbank. Vor dem Austausch sichert sie die SQLite-Datenbank. Ein lokaler Hilfsprozess wartet auf das Ende der alten App und vertauscht beide Verzeichnisse atomar. Beendet sich die neue App vor ihrer Startbestätigung, wird die bisherige Version zurückgetauscht und geöffnet. Wenn der Start nach 90 Sekunden noch aussteht, bleibt die alte Kopie im temporären Verzeichnis erhalten. Die Datenbank wird nicht automatisch zurückgesetzt. Installation ohne Administratorrechte nur bei Schreibzugriff auf den Installationsordner.

### Laufzeit und Ausfälle

Optional verhindert **Keep Mac Awake** den automatischen Ruhezustand im Netzbetrieb. Der Schalter ist anfangs aus und wird in den App-Einstellungen gespeichert. IOKit meldet die Energiequelle. Die App hält nur bei Netzbetrieb eine eigene PreventUserIdleSystemSleep-Assertion. Bei unbekannter Energiequelle, Akkubetrieb, Abschalten oder Beenden wird sie freigegeben. Keine Änderung der globalen Energieeinstellungen. Display, Bildschirmsperre, Deckel und manueller Ruhezustand bleiben unter Kontrolle von macOS.

Im Wachzustand stündlich nach neuen Marktdaten suchen. Letzten erfolgreichen Snapshot und Abrufzeitpunkt dauerhaft speichern. Nach Login, Neustart, Standby oder Verbindungsabbruch zuerst das Datenalter prüfen und veraltete Empfehlungen sperren. Den nächsten erlaubten Abruf nutzen, ohne ausgelassene Anfragen gesammelt nachzuholen. Historie nur nachladen, wenn die Quelle entsprechende Daten liefert und ihre Abrufgrenzen es zulassen. Fehlende Stunden sichtbar lassen. Während einer Pause gibt es keine lokalen Scans oder Meldungen.

Entwicklungsziele für den M1 sind unter 200 MB RAM im Hintergrund, unter 1 % CPU im Leerlauf und unter 5 GB zusätzlicher Speicher pro Jahr. Vor Freigabe mit Messwerten prüfen. Für die Speicherprognose Datenbank, Indizes und lokale Sicherungen einbeziehen. Ältere Marktinformationen bei Bedarf verdichten und das persönliche Handelsbuch vollständig erhalten.

### Schnittstellen

Marktimport, Bewertungslogik, Persistenz und Oberfläche getrennt halten. Für eine optionale Cloud-Migration einen versionierten Export mit Wiederherstellung vorsehen. Keine Cloud-Infrastruktur im lokalen Lieferumfang. Keine Schlüssel im Addon, Git oder Log.

Der in die App integrierte Datenaustausch ist als asynchrone Brücke geplant. Keine direkte Netzwerkverbindung des Addons voraussetzen. Zuerst manuell importierbare, versionierte Daten mit Markt, Erstellzeit, Ablauf und Größe testen. Für die Rückrichtung SavedVariables nach bestätigtem Schreibzeitpunkt lesen. Keine konkurrierenden Schreibzugriffe auf Clientdateien. Bei fehlender Brücke bleibt das Dashboard eigenständig nutzbar. Keine Live-Synchronisation versprechen.

Kernobjekte sind Markt, Itemvariante, Snapshot, Preisstufe, Charakter, Beruf, Rezept, Empfehlung, Reservierung, Einkaufslos, Bestandsbewegung, Verarbeitung, Auktion, Erlös und Gebühren. Eindeutige Ereignis-IDs verhindern Doppelbuchungen nach Neustart. Teilverkäufe nutzen je Variante FIFO als vorgeschlagene Kostenmethode. Simulation und reale Vorgänge bleiben strikt getrennt. Zeitstempel in UTC speichern und lokal in Europe/Berlin anzeigen.

## 7. Auswertung und Benachrichtigungen

Dashboard mit freiem Gold, gebundenem Kapital, geschätztem Bestandswert, realisiertem Gewinn pro Tag, Woche und Monat, ROI, Verkaufsquote, Haltedauer und Gewinn pro aktiver Minute. Detailansichten für Preisverlauf, Tageszeiten, Strategien, Ladenhüter, Rückläufer und Prognosefehler.

Optionale Telegram- oder Discord-Meldungen enthalten Markt, Datenalter, Menge, Maximalpreis, Investition, Zielpreis, Gewinnspanne und Strategie. Doppelte Meldungen unterdrücken. Versand erst nach Einrichtung durch den Nutzer. Offline-Hinweise dienen zur erneuten Prüfung im Spiel.

Paper Trading simuliert mit späteren Snapshots konservative und optimistische Szenarien einschließlich unverkaufter Ware. Backtests verwenden für jede Entscheidung nur damals verfügbare Informationen. Eigene Verkaufsdaten verbessern später die Schätzung. Ergebnisse und Änderungen an Regeln bleiben nachvollziehbar.

## 8. Machbarkeit und Quellen

Am 14.12.2026 wurde ein Live-Marktüberblick von [Auction House](https://auctionhouse.tk.gg/data/) in SQLite importiert. Die Zuordnung EU PvP Horde folgt der Anbietergruppierung mit grp 1, Haus 113 und Schlüssel eu-2-113. Das generische Feld ruleset_name trägt auch hier den Wert Normal. Der Ingame-Abgleich mit dem englischen Client steht noch aus.

Die Quelle liefert UTC-Zeitstempel in Millisekunden. Die Spaltennamen aus f ordnen jedem Item die Werte aus o zu. Gespeichert werden ask, ask2 und median als Kupfer pro Stück, listed als Stückzahl, listings als Auktionszahl, depth5 als Stückzahl im Bereich bis 5 % über dem günstigsten Preis und vol24 als geschätzter Absatz. Fehlende Werte bleiben NULL. Ein Angebot ohne Stückpreis ist nur bei leerem Bestand zulässig. Die Übersicht trennt keine Itemvarianten. Vor einem Kauf müssen Variante, Preisstufen und Mengen am AH bestätigt werden.

Eine eindeutige Kombination aus Markt und Quellzeit verhindert Doppelimporte. Abrufversuche werden unabhängig von erfolgreichen Importen gespeichert. Ab 90 Minuten Quellalter gilt ein Datensatz vorläufig als veraltet. Lücken werden aus gerundeten Zeitabständen geschätzt. Dieser Schwellenwert ist eine Projektentscheidung.

- [Marktdaten und Nutzungsbedingungen](https://auctionhouse.tk.gg/data/) beschreiben stündliche Snapshots, geschätzte Verkäufe und maximal einen Abruf pro Markt und Stunde. Der Import nutzt den Endpunkt /api/m/eu-2-113. Ein direkter Blizzard-Adapter bleibt optional.
- [EU PvP Horde](https://wowfah.com/eu/pvp/horde) dient als Vergleich für Markt und Datenalter. Externe Daten reichen für historische Bewertungen. Kurzfristige Angebote erfordern eine erneute AH-Prüfung.
- [Berufe in Forever](https://www.wowhead.com/forever/de/guide/professions/overview) liefert die Rangbezeichnungen und Obergrenzen.
- [Blizzard EULA](https://www.blizzard.com/en-us/legal/08b946df-660a-40e4-a072-1fbde65173b1/blizzard-end-user-license-agreement) und [Beispiel für Posting in Forever](https://www.curseforge.com/wow/addons/blackthornes-tradeskills/files/9535745) dienen zur Einordnung der manuellen Bestätigungen.

Vor Addon-Entwicklung Build und Interface-Version, verfügbare AH-Ereignisse, Suchlimits, Preisbestätigung, Teilkäufe, Posting, Gebühren, Postzuordnung, Rezeptzugriff und Datenaustausch prüfen. Pro Ergebnis Build, Datum und Beleg festhalten. Bei fehlender Unterstützung bleibt der jeweilige Schritt manuell.

## Fortlaufender Strategievergleich

Die bisherigen Depots laufen separat weiter. Die drei neuen Depots buchen ausschließlich automatisch ab dem gleichen frischen Marktstand mit je 100g und identischen Ausgangsdaten. Der Vergleich läuft ohne Frist, Mindestdauer oder Stichtag. Tests, Auswertungen und Entwicklung erfolgen parallel. Die Anzeige begrenzt nur die Anzahl der dargestellten Läufe. Alle Daten bleiben erhalten. Keine automatische Freigabe für echtes Gold.

Adaptive übernimmt die konservativen Teilverkäufe mit höchstens 10 % des geschätzten Stundenabsatzes. Optimistic simuliert vollständige Verkäufe bei erreichtem Ziel als optimistischen Vergleich. Alle Schwellen sind Testannahmen. Adaptive benötigt mindestens sechs lokale Preise der vorherigen acht Stunden. Median der letzten drei gegen ältere Preise dieses Fensters muss über 90 % liegen. Ein Preis unter 60 % des lokalen Tagesmedians oder ein Quartilsabstand über 30 % des Medians sperrt den Kauf. Bei mindestens 15 % Streuung oder fehlendem Wochenmedian gilt ein Limit von 5g, sonst 10g. Maximal 200 Einheiten, 2 % des geschätzten Tagesabsatzes und 10 % der in den vorherigen acht Stunden geschätzten Verkäufe. Lokale Mediane über sieben und 30 Tage deckeln das Kaufziel, sobald der Zeitraum erreicht und mindestens 75 % der Stunden belegt sind.

Nach 24 Stunden darf das Ziel ab dem folgenden Stand bis zum kostendeckenden Preis fallen. Ab 72 Stunden darf es zum beobachteten Preis auch unter den Einstand sinken. Ohne ausreichenden Umsatz bleibt die Position offen. Nach vollständigem Verkauf gilt eine 24-stündige Kaufsperre für das Item.

Vermögen = Bargeld plus Restmenge zum letzten Angebotspreis nach je Einheit aufgerundeter 5-%-Gebühr. Fehlende Preise lassen den Gesamtwert offen. Verlorene Anzahlungen, konkurrierende Auktionen und tatsächlicher Absatz bleiben unsicher. Verkaufte Stückzahl geteilt durch gekaufte Stückzahl misst den Abverkauf. Teilverkäufe zählen mit ihrem jeweiligen Einstand zur mittleren Kapitalbindungsdauer. Das Alter offener Ware wird separat nach Einstand gewichtet.

## Marktanalyse und historische Simulation ab v0.3.9

Alle Auswertungen beziehen sich auf lokal importierte Daten für WoW Forever EU PvP Horde. Als Preisrisiko dient der Quartilsabstand geteilt durch den unteren Median ab sechs Angebotspreisen. Unter 15 % gilt die Streuung als niedrig, über 30 % als hoch. Dies ist keine Absicherung gegen einzelne Preissprünge. Bei mindestens sechs Beobachtungen mit Preis und Umsatz schätzen wir den stündlichen Absatz am gewählten Ziel anhand von 10 % des geschätzten Stundenumsatzes, je Stunde abgerundet. Liegt der Preis unter dem Ziel, zählt die Stunde mit null. Fehlende Daten werden ausgelassen. Die geschätzte Verkaufsdauer ergibt sich aus der Menge geteilt durch diesen Durchschnitt, auf volle Stunden aufgerundet. Diese Schätzung berücksichtigt keine spätere Zieländerung.

Für den Vergleich lokaler Uhrzeiten werden mindestens zwei Stunden mit jeweils drei verschiedenen Beobachtungstagen benötigt. Der Einkaufsindikator vergleicht den unteren Median der Angebotspreise, der Verkaufsindikator den entsprechenden Wert bei positivem geschätztem Umsatz. Die Daten belegen keine Abschlüsse zu diesen Preisen. Ab 24 Stunden mit Restbestand wird ein Los als langsamer Verkäufer markiert.

Der Backtest bindet das lokale Archiv schreibgeschützt ein. Eine separate SQLite-Datenbank im Arbeitsspeicher führt alle drei Vergleichsstrategien mit denselben Regeln und wählbarer Mindest-ROI aus. Nur beim Import frische, chronologisch fortschreitende Stände werden zugelassen. Frühere Preise bis zu 30 Tage vor dem gewählten Zeitraum dienen nur der Vorhistorie. Die erste Buchung ist erst im Testzeitraum möglich. Ausgelassene Stunden werden nicht ergänzt. Maßgeblich sind die archivierten Signale des jeweiligen Snapshots. Für Altbestände ohne Signale gibt es keine rückwirkend erfundenen Daten. Das Verfahren ist eine hypothetische Wiederholung mit aktuellen Regeln, keine Validierung anhand realer Verkäufe.

## v0.4.0 · Preisprüfung am AH

Recherche am 15.12.2026. [Everloot](https://everloot.app/changes?region=eu&show=posts&sort=title) meldet 1.60.1.71427 seit 14.12.2026. [Forever-Kompatibilität](https://github.com/daniam-dev/wow-forever-addons/blob/main/docs/compatibility.md) dokumentiert Interface 16001 und Lua 5.1. [OrderBook im Forever-Addon](https://github.com/chromag316/Forged_ForeverAuctionHouse/blob/main/OrderBook.lua) belegt als Referenz die Nutzung von SendSearchQuery, IsThrottledMessageSystemReady, Commodity-Preisfeldern, HasFullCommoditySearchResults und den Ereignissen COMMODITY_SEARCH_RESULTS_UPDATED und COMMODITY_SEARCH_RESULTS_ADDED. Diese Quellen ersetzen keinen eigenen Live-Test. Der persönliche Build wird mit /gq info ermittelt. Es gibt keine Annahme über feste Suchquoten.

Die App liefert das separate Addon aus dem lokalen Paket. Das Dashboard exportiert eine einzelne Commodity aus einer unabhängigen Conservative-Vorschau ohne Bestandsabzug. Das Format GQ1 enthält den Markt eu-2-113, Snapshot, Erstellung und Ablauf in UTC-Sekunden, Item-ID, Menge, Kupferlimit pro Stück und eine Prüfsumme gegen Kopierfehler. Keine Signatur. Höchstens 128 Zeichen, 100000 Stück und 10g Gesamtlimit. Der Code verfällt nach höchstens zehn Minuten und spätestens 90 Minuten nach dem Snapshot.

Das Addon verlangt die Bestätigung des EU-PvP-Horde-Marktes. Die Fraktion wird zusätzlich geprüft, die Region bei vorhandener Funktion. Haus 113 und PvP-Zugehörigkeit werden nicht automatisch nachgewiesen. Eine explizite Betätigung löst genau eine Suche am geöffneten AH aus. Keine automatische Wiederholung. Nur vollständige, passende Antworten innerhalb von zwölf Sekunden zählen. Eigene Mengen werden abgezogen oder bei unklarer Zuordnung die betroffene Stufe ausgelassen. Alle erforderlichen Stufen müssen innerhalb des Limits liegen. Keine Freigabe bei Teilmenge. Eine Meldung gilt höchstens 30 Sekunden und wird bei beobachteter Änderung der Gesamtkosten, höchsten Stufe oder Stufenzahl verworfen. Keine Preisreservierung, kein Kauf und keine Rückbuchung ins Dashboard. Echte Kaufbestätigung, Teilkäufe und Posting bleiben offen.

## v0.4.1 · Einkaufsliste mit Goldlimit

Am 15.12.2026 bestätigte die Ingame-Ausgabe für v0.4.0 Build 1.60.1.71427, Interface 16001 und die erkannten Commodity-Funktionen. Ein Nutzer-Screenshot zeigt für Item 6889 eine Stufe mit 133 Stück zu je 730 Kupfer unter dem Limit von 749 Kupfer. Der Test belegt den lesenden Einzelabruf. Er belegt weder Käufe noch vollständige Listenabrufe.

GQ2 ergänzt pro Item den Zielpreis und unterstützt bis zu 256 eindeutige Einträge in einem Code. Die bisherigen Zeit- und Preisgrenzen gelten weiterhin. GQ1 bleibt als Einzelprüfung ohne Gewinnprognose lesbar. Das neue Addon zeigt acht Einträge pro Seite. Es fragt Itemdaten bei Bedarf nach und verwendet die ID als Ersatz, solange der Client keinen Namen liefert.

Nach Bestätigung des Marktes und Klick auf Check list erfolgt jeweils eine Suche. Vor dem nächsten Versand wird die Bereitschaft des AH abgefragt. Keine erneute Suche nach Zeitüberschreitung ohne manuelles Starten einer weiteren Prüfung. Jede Stufe wird nach Abzug eigener Angebote in aufsteigender Preisfolge ausgewertet. Für die Mengenberechnung zählen Stücklimit, Preisgrenze, Angebot und das verbleibende Charaktergold. Das ist eine rein rechnerische Zuordnung ohne zusätzliche Goldreserve. Vergleichswerte pro Item mit dem gesamten Charaktergold stehen im Tooltip. Das simulierte Depot bleibt getrennt.

Prognose in Kupfer = bezahlbare Menge mal abgerundeter Nettozielpreis je Einheit minus geschätzte Anschaffungskosten. Die ROI bezieht sich auf diese Kosten. Der Gesamtbetrag ist eine Summe zeitversetzter Beobachtungen. Eine Änderung am Charaktergold, ein geändertes bereits berücksichtigtes Ergebnis oder Schließen des AH verwirft die Prüfung. 30 Sekunden nach Abschluss oder bei Codeablauf verschwindet die Schätzung. Kein Kauf und keine Reservierung.

## v0.4.2 · Budgetvergleich und Risikogrenzen

Der Nutzer-Screenshot vom 15.12.2026 bestätigt unter v0.4.1 auf Build 1.60.1.71427 einen Durchlauf mit elf abgefragten Items. Von 62132 Kupfer gingen rechnerisch 61420 an Small Egg und 710 an Mageroyal. Zwei Kupfer blieben übrig. Diese Konzentration motiviert die neue Verteilung.

GQ3 liefert maximal 24 Kandidaten nach geschätztem Bruttogewinn. Das bisherige 80g-Referenzbudget entfällt beim Export. Die Vorauswahl behält die grundlegenden Marktfilter, mindestens 3000 Kupfer Bruttogewinn, bis zu 10 % des geschätzten Tagesumsatzes, die bekannte Tiefe, maximal 100000 Einheiten und 500g pro Kandidat. Die App exportiert zusätzlich den Snapshot-Preis, ein Risikomerkmal und einen historischen Absatzwert. Die Hintergrunddepots bleiben unverändert.

Der Absatzwert verwendet bis zu 72 Stunden lokaler Daten und mindestens sechs Beobachtungen mit Preis und Umsatz. Für Stunden ab dem Zielpreis zählen jeweils 10 % des geschätzten Stundenabsatzes abgerundet, darunter null. Division durch die Zahl verwertbarer Beobachtungen ergibt Einheiten je Stunde, übertragen in Tausendsteln. Bei unbekanntem oder fehlendem Absatz, weniger als sechs Preisen, Quartilsabstand ab 15 % des unteren Medians oder letztem Preis unter 90 % dieses Medians gilt das reduzierte Risikolimit. Die ETA teilt die geplante Menge durch den Absatzwert und rundet auf volle Stunden auf. Unsichere Verkaufsprognosen bleiben Schätzungen.

Nach jedem Ergebnis und jeder Änderung vergleicht das Addon alle bereits gelesenen Preisstufen erneut. Jedes Stück muss nach abgerundeter Nettoauszahlung am Verkaufsziel die Mindest-ROI erfüllen. Priorität je Stufe = Nettorendite mal Absatzfaktor mal Risikofaktor. Der Absatzfaktor steigt linear von 0,5 bis 1 bei vollständigem erwartetem Abverkauf der Kandidatenmenge in 24 Stunden. Der Risikofaktor beträgt 0,5 für hohes Risiko, sonst 1. Bei Gleichstand zählt die Listenreihenfolge. Die Heuristik garantiert keine optimale Rendite. Grenzen je Item und Reserve beziehen sich auf das gesamte gewählte Budget. Verfügbare Beträge werden in Kupfer abgerundet. Ausschlüsse gelten für den aktuellen Import. Budget und Ausschlüsse sind lokal und lösen keine weiteren Suchen aus.

Die vereinfachte Übertragung nutzt **Copy AH list** und einmaliges Einfügen in /gq. [Forever-Speicherverhalten](https://wowforeveraddons.com/articles/wow-forever-addon-settings-not-saving) beschreibt den Schreibzeitpunkt von SavedVariables bei Logout oder Reload. Die Einstellungen werden über GoblinQuantSettings gesichert. Für laufende Marktangebote bleibt der manuelle Import die verlässlichere Übergabe. Keine parallelen Schreibzugriffe auf Clientdateien.

## Machbarkeitsprüfung zum Datenaustausch · 15.12.2026

Ziel für den nächsten Prototyp ist ein einziger regulärer Bedienvorgang nach einmaliger Einrichtung. Der Spieler öffnet das Horde-AH auf EU PvP. Das Addon prüft nach expliziter Aktivierung automatisch eine begrenzte Beobachtungsliste und zeigt die Ergebnisse an. Kein Kauf und kein Posting. Die bestehende manuelle Prüfung bleibt als Ausweichweg erhalten. Dies ist ein Entwurf, keine Funktion von v0.4.2.

### Befunde

- In v0.4.2 speichert das Addon nur GoblinQuantSettings. Die 24 Antworten im Nutzer-Screenshot vom 15.12.2026 auf Build 1.60.1.71427 belegen den Listenablauf, keine persistente Übertragung. Die Mac-Simulation und die ingame ermittelten Angebote haben verschiedene Datenquellen.
- Der Test mit dem verpackten Lua-5.1-Parser akzeptierte den GQ3-Code bei frischer Quelle bis Sekunde 599 und verwarf ihn bei 600. Bei einer 85 Minuten alten Quelle lagen die Grenzen bei 299 und 300 Sekunden. Die Datei eines vorab kopierten Prüfcodes allein löst das Problem für längere Sitzungen nicht.
- [ForeverSaveMyConfig](https://github.com/tomqwu/wow_forever_save_my_config) verwendet eine generierte Addon-Datei für den nächsten Login oder Reload. [WoW Tools Forever](https://www.curseforge.com/wow/addons/wow-tools-forever) verwendet Reload für den Austausch. Für Build 71427 ist kein laufendes Neueinlesen beliebiger externer Dateien durch die bereits geladene Addon-Instanz belegt.
- [AHledger](https://ahledger.com/addon) beschreibt automatisches Starten beim Öffnen, Export über SavedVariables und Import nach Logout oder Reload. [Forged Forever Auction House](https://github.com/chromag316/Forged_ForeverAuctionHouse) nutzt seitenweise Suche und berichtet von ausbleibenden ReplicateItems-Ergebnissen. [Time is Money Forever](https://www.curseforge.com/wow/addons/time-is-money-forever/files/10138596) beschreibt dagegen ReplicateItems. Kein Vollscan als Abhängigkeit. Keine belegte zuverlässige Ausgabe lokaler strukturierter Ergebnisse über ein Log ohne Chatnachrichten. Kein Zugriff auf private Chatlogs.
- [Google Drive für macOS](https://support.google.com/drive/answer/13401938) kann einen vom Nutzer gewählten Berichtspfad synchronisieren. Die verbundene Drive-Integration unterstützt die Suche und das Lesen freigegebener Textdateien auf Anfrage. Der Zugriff auf eine tatsächlich synchronisierte Datei ist noch zu prüfen.

### Vorschlag für den nächsten Test

1. Einmalig den WoW-Forever-Ordner und den Markt bestätigen. Mac-App pflegt eine beim Installieren bereits in der TOC eingetragene Datendatei mit numerischen Referenzwerten, Item-IDs, Markt, Zeitstempel und Schema. Nur validierte Werte in festem Format atomar ersetzen. Keine externen Lua-Skripte übernehmen. Kein Schreiben in SavedVariables. Beim natürlichen Login liest das Addon die Datei und zeigt ihr Alter an.
2. Beobachtungsliste von kurzlebigen Kaufkandidaten trennen. Auch bei alten Referenzen dürfen die IDs für einen neuen reinen Preisabruf dienen. Ab 90 Minuten keine aktuelle Empfehlung, Rendite oder Kapitalzuteilung aus diesen Referenzen darstellen. Neue Referenzen beim nächsten Login oder bei freiwilligem Reload übernehmen. Für sofortige Aktualisierung bleibt der bisherige manuelle Code möglich. Keine Verlängerung der bisherigen GQ3-Fristen.
3. Am geöffneten AH einmalig bis zu 24 gezielte, gedrosselte Abfragen. Marktbindung, doppelte Öffnungsereignisse, konkurrierende Suche durch Auctionator, Abbruch beim Schließen, fehlende Antworten und Neutral-AH prüfen. Bei unklarer Marktzuordnung keine automatische Bewertung. Nur bei eindeutig zugeordnetem und aktiviertem Markt ohne Bestätigung pro Besuch starten.
4. Abgeschlossene Ergebnisse vor dem Ausblenden getrennt vom UI in einem begrenzten Addon-Verlauf ablegen. Mac liest nach regulärem Logout, Spielende oder freiwilligem Reload nur die GoblinQuant-Datei als Daten, ohne Lua auszuführen. Schreibabschluss, Schema, Vollständigkeit, Markt und Dubletten prüfen. Kein Echtzeitversprechen, keine stillen Verluste bei mehreren Scans. Bei Absturz vor dem Speichern kann das letzte Ergebnis fehlen.
5. Für v0.4.3 wurde GitHub als einziger optionaler Exportweg gewählt. Die Mac-App prüft vor jedem Schreiben die feste Repo-ID, den Namen und die private Sichtbarkeit. Keine Weiterleitungen. Token im Schlüsselbund. Bei Fehlern erneuter Versuch nach zwei Minuten. Lokale Simulation und Preisprüfung bleiben unabhängig.

## Umsetzung v0.4.3

Die App aktualisiert die Referenzdatei im Addon bei einem neuen Marktstand. GQ3 dient dort als geprüftes Datenformat mit Erstellung zum Snapshotzeitpunkt. Für die Beobachtungsliste gilt die 90-Minuten-Grenze. Eingefügte Codes behalten die Zehn-Minuten-Frist. Die einmalige Bestätigung per `/gq auto` bindet den Realm lokal. EU, Horde und eine von drei Hauptstädten werden geprüft. Die Wahl des PvP-Realms bestätigt der Spieler. Der Scan startet eine Sekunde nach dem Öffnen und verwendet die bestehende Drosselung.

AH1 enthält höchstens 30 abgeschlossene GQ3- oder automatische Listenprüfungen mit Marktkennung, Unix-Zeit, gewähltem Budget, Prozentgrenzen und je Item ID, Zeit, Preiswerten, Zuteilung, Kosten, geschätztem Gewinn, Stunden und Status. Die App liest ausschließlich diese strukturierte Liste aus einer einzelnen Account-Datei. Sie exportiert weder Pfade noch Account-, Realm-, Charakter- oder Verkäufernamen. Die Simulation nutzt den bestehenden Bericht zum Snapshotzeitpunkt. Bei aktiviertem Export verbleiben beide Dateien lokal und ältere Stände im privaten Git-Verlauf.

## Realmprüfung v0.4.4

Die Diagnose des englischen Forever-Clients in Thunder Bluff ergab EU, Horde und ein geöffnetes AH, aber keinen sichtbaren Realmnamen. Bei der Bestätigung über `/gq auto` bevorzugt das Addon eine positive Realm-ID, danach einen nicht leeren Namen und zuletzt eine gültige Spieler-GUID als lokale Bindung an einen einzelnen Charakter. Eine bestehende Bindung wird nur durch eine erneute ausdrückliche Bestätigung geändert. Ohne Identität gibt es keinen automatischen Start. Die Kennungen werden weder im Chat ausgegeben noch in die Berichte übernommen. Die Wahl des PvP-Realms bestätigt weiterhin der Spieler.

## Trennung der Eingabemodi v0.4.5

Das manuelle Codefeld bleibt beim automatischen Start unverändert und ausgeblendet. Solange der automatische Start aussteht oder der automatische Modus aktiv ist, werden Textänderungen ignoriert. Erst das explizite Öffnen des manuellen Imports aktiviert die Eingabe wieder.
