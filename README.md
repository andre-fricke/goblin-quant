# GoblinQuant

Handelsassistent für WoW Forever · EU PvP · Horde · englischer Client

**v0.3.0** analysiert Marktüberblicke in SQLite und simuliert Käufe und Verkäufe auf der Kommandozeile. Der vollständige manuelle Handelsablauf ist für v1.0 geplant.

Geplant sind eine eigenständige `GoblinQuant.app` für Apple Silicon und ein WoW-Addon. Die App bündelt Python, SQLite, den stündlichen Import, die Menüleistensteuerung und das lokale Dashboard. Es sind keine separaten Installationen von Python, Docker oder PostgreSQL und kein Cloud-Konto vorgesehen.

- [Gesamtkonzept](CONCEPT.md) enthält alle fachlichen und technischen Entscheidungen.
- [Roadmap](ROADMAP.md) definiert überprüfbare Versionsziele.
- [Projektregeln](AGENTS.md) sichern die Übergabe zwischen Sessions.
- [Änderungen](CHANGELOG.md) dokumentieren veröffentlichte Stände.

## Entwicklungsstand testen

Python ab 3.10 mit SQLite genügt für diese Vorabversion. Keine zusätzlichen Python-Pakete erforderlich. Wer nur die geplante Mac-App nutzen möchte, kann bis zur Paketierung warten.

```sh
python3 -m unittest -v
python3 goblinquant.py sync
python3 goblinquant.py status
```

Der Befehl `sync` ruft einmalig [Auction House](https://auctionhouse.tk.gg/data/) ab. Ein automatischer Hintergrundlauf folgt erst mit der App. Pro Datenbank wird höchstens ein Versuch pro Stunde zugelassen, auch nach Fehlern. Bitte denselben Markt nicht parallel aus mehreren Datenbanken abrufen. `status` arbeitet offline. Die Standarddatei liegt unter `~/Library/Application Support/GoblinQuant/market.sqlite3`.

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

Start mit 100g, 20g Reserve und höchstens 10g pro Item. Die Simulation nimmt 5 % Gebühr und keine verlorenen Deposits an. Der Absatz ist geschätzt. Ein erreichter Angebotspreis belegt keinen Verkauf. Details stehen in [Abschnitt 4 des Konzepts](CONCEPT.md).

Datenbanken aus v0.2 bleiben erhalten. Für alte Zeilen fehlen die historischen Kennzahlen. Sie werden bei erneutem Import der ursprünglichen JSON-Datei ergänzt. Andernfalls genügt der nächste neue Snapshot. Vor einem Versionswechsel die geschlossene Datenbank sichern.
