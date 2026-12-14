# GoblinQuant

Handelsassistent für WoW Forever · EU PvP · Horde · englischer Client

**v0.2.0** importiert einen Marktüberblick in SQLite. Dies ist ein Entwicklungsstand für die Kommandozeile. Die erste wirtschaftlich prüfbare Version ist v0.3 mit simuliertem Handel. Der vollständige manuelle Handelsablauf ist für v1.0 geplant.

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

Die Daten sind eine Übersicht je Item. Der günstigste Stückpreis gilt nicht automatisch für die gesamte gelistete Menge. Die Übersicht enthält weder alle Preisstufen noch verifizierte eigene Verkäufe. Es gibt noch keine Kaufempfehlungen oder Spielaktionen.
