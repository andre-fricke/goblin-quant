# GoblinQuant

Handelsassistent für WoW Forever · EU PvP · Horde · englischer Client

**v0.1.1** enthält die Planung. Es gibt noch keine ausführbare Anwendung. Die erste wirtschaftlich prüfbare Version ist v0.3 mit simuliertem Handel. Der vollständige manuelle Handelsablauf ist für v1.0 geplant.

Geplant sind eine eigenständige `GoblinQuant.app` für Apple Silicon und ein WoW-Addon. Die App bündelt Python, SQLite, den stündlichen Import, die Menüleistensteuerung und das lokale Dashboard. Es sind keine separaten Installationen von Python, Docker oder PostgreSQL und kein Cloud-Konto vorgesehen.

- [Gesamtkonzept](CONCEPT.md) enthält alle fachlichen und technischen Entscheidungen.
- [Roadmap](ROADMAP.md) definiert überprüfbare Versionsziele.
- [Projektregeln](AGENTS.md) sichern die Übergabe zwischen Sessions.
- [Änderungen](CHANGELOG.md) dokumentieren veröffentlichte Stände.

Als Nächstes wird ein einzelner Marktimport geprüft. Dabei sind Datenquelle, Marktkennung, Preiseinheit und Zeitstempel zu bestätigen. Bis dahin sind alle Handelswerte reine Konfigurationsvorschläge.
