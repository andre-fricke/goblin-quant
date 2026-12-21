"""GoblinQuant market importer for WoW Forever. Python 3.10+."""

import argparse
import json
import sqlite3
import time
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError

import trading
import history

VERSION = Path(__file__).with_name("VERSION").read_text(encoding="ascii").strip()
MARKET = "eu-2-113"
URL = f"https://auctionhouse.tk.gg/api/m/{MARKET}"
DATABASE = Path.home() / "Library/Application Support/GoblinQuant/market.sqlite3"
HOUR = 3_600_000
STALE_AFTER = HOUR * 3 // 2
MAX_BYTES = 16 * 1024 * 1024
FIELDS = ("ask", "ask2", "listed", "listings", "depth5", "median", "vol24")


def open_db(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path)
    db.execute("PRAGMA foreign_keys=ON")
    db.executescript("""
        CREATE TABLE IF NOT EXISTS ah_checks(
            market TEXT PRIMARY KEY, source TEXT NOT NULL DEFAULT 'general', latest TEXT);
        CREATE TABLE IF NOT EXISTS polls(
            market TEXT PRIMARY KEY, attempted_ms INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS snapshots(
            id INTEGER PRIMARY KEY, market TEXT NOT NULL, source_ms INTEGER NOT NULL,
            imported_ms INTEGER NOT NULL, items INTEGER NOT NULL, units INTEGER NOT NULL,
            listings INTEGER NOT NULL, UNIQUE(market, source_ms));
        CREATE TABLE IF NOT EXISTS items(
            id INTEGER PRIMARY KEY, name TEXT);
        CREATE TABLE IF NOT EXISTS name_changes(
            item INTEGER,learned INTEGER,original TEXT,name TEXT,PRIMARY KEY(item,learned));
        CREATE TRIGGER IF NOT EXISTS remember_name BEFORE UPDATE OF name ON items
        WHEN OLD.name IS NOT NEW.name BEGIN
            INSERT OR REPLACE INTO name_changes VALUES(OLD.id,
                (SELECT imported_ms FROM snapshots ORDER BY id DESC LIMIT 1),OLD.name,NEW.name);
        END;
        CREATE TABLE IF NOT EXISTS quotes(
            snapshot_id INTEGER NOT NULL REFERENCES snapshots,
            item_id INTEGER NOT NULL REFERENCES items,
            ask_copper INTEGER, next_ask_copper INTEGER, units INTEGER NOT NULL,
            listings INTEGER NOT NULL, depth5 INTEGER, median_copper INTEGER,
            estimated_sold_24h INTEGER, PRIMARY KEY(snapshot_id, item_id)
        ) WITHOUT ROWID;
    """)
    trading.setup(db)
    history.setup(db)
    return db


def integer(value, minimum=0):
    if type(value) is not int or not minimum <= value < 2**63:
        raise ValueError(f"Expected integer >= {minimum}, got {value!r}")
    return value


def parse(data, now):
    house = data["house"]
    # ruleset_name describes the API namespace. The source maps PvP by grp.
    expected = {"key": MARKET, "region": "eu", "grp": 1, "house": 113,
                "faction": "horde", "ruleset": 2}
    if not isinstance(house, dict) or any(house.get(k) != v for k, v in expected.items()):
        raise ValueError("Wrong auction house, expected EU PvP Horde")
    stamp = integer(data["t"], 1_000_000_000_000)
    if stamp != house["snapshot"] or stamp > now + 300_000:
        raise ValueError("Inconsistent or future snapshot time")
    fields = data["f"]
    if not isinstance(fields, list) or len(set(fields)) != len(fields):
        raise ValueError("Invalid column names")
    indexes = [fields.index(key) for key in FIELDS]
    rows = {}
    for item in data["items"]:
        key = integer(item["id"], 1)
        name = item.get("name")
        values = item["o"]
        if key in rows or not isinstance(values, list) or len(values) != len(fields):
            raise ValueError(f"Duplicate or malformed item {key}")
        if name is not None and not isinstance(name, str):
            raise ValueError(f"Invalid name for item {key}")
        quote = tuple(values[i] for i in indexes)
        ask, second, units, listings, depth, median, sold = quote
        integer(units)
        integer(listings)
        for price in (ask, second, median):
            if price is not None:
                integer(price, 1)
        if sold is not None:
            integer(sold)
        if (depth is not None and integer(depth) > units) or listings > units:
            raise ValueError(f"Inconsistent quantities for item {key}")
        if (ask is None) != (units == 0) or (second is not None and (not ask or second <= ask)):
            raise ValueError(f"Inconsistent price levels for item {key}")
        rows[key] = (name, quote)
    totals = (len(rows), sum(q[2] for _, q in rows.values()),
              sum(q[3] for _, q in rows.values()))
    if not rows or totals != tuple(integer(house[k]) for k in ("items", "units", "listings")):
        raise ValueError("Incomplete snapshot or incorrect totals")
    return stamp, totals, rows


def ingest(db, data, now):
    stamp, totals, rows = parse(data, now)
    features = list(trading.signals(data["items"], rows))
    with db:
        cursor = db.execute("""
            INSERT INTO snapshots(market, source_ms, imported_ms, items, units, listings)
            VALUES(?,?,?,?,?,?) ON CONFLICT(market, source_ms) DO NOTHING
        """, (MARKET, stamp, now, *totals))
        if not cursor.rowcount:
            existing = db.execute("SELECT id FROM snapshots WHERE market=? AND source_ms=?",
                                  (MARKET, stamp)).fetchone()[0]
            if not db.execute("SELECT 1 FROM signals WHERE snapshot_id=?", (existing,)).fetchone():
                saved = dict(db.execute("SELECT item_id, ask_copper FROM quotes WHERE snapshot_id=?",
                                        (existing,)))
                if saved != {key: q[0] for key, (_, q) in rows.items()}:
                    raise ValueError("Conflicting snapshot")
                db.execute("INSERT OR IGNORE INTO late_signals VALUES(?,?)",(existing,now))
                db.executemany("INSERT INTO signals VALUES(?,?,?,?,?)",
                               ((existing, *feature) for feature in features))
            if not db.execute("SELECT 1 FROM overview_data WHERE snapshot=?", (existing,)).fetchone():
                saved = dict(db.execute("SELECT item_id, ask_copper FROM quotes WHERE snapshot_id=?", (existing,)))
                if saved != {key: q[0] for key, (_, q) in rows.items()}:
                    raise ValueError("Conflicting snapshot")
                history.archive_overview(db, existing, data, now)
            return "duplicate"
        db.executemany("""
            INSERT INTO items VALUES(?,?) ON CONFLICT(id) DO UPDATE SET name=excluded.name
            WHERE excluded.name IS NOT NULL AND items.name IS NOT excluded.name
        """, ((key, name) for key, (name, _) in rows.items()))
        db.executemany("INSERT INTO quotes VALUES(?,?,?,?,?,?,?,?,?)",
                       ((cursor.lastrowid, key, *q) for key, (_, q) in rows.items()))
        db.executemany("INSERT INTO signals VALUES(?,?,?,?,?)",
                       ((cursor.lastrowid, *feature) for feature in features))
        history.archive_overview(db, cursor.lastrowid, data, now)
    return "imported"


def download():
    return request_json(URL)


def detail(item, hours):
    if not 1<=integer(hours)<=720:
        raise ValueError("Invalid history window")
    return request_json(f"{URL}/item/{integer(item,1)}?hours={hours}")


def request_json(url):
    request = Request(url, headers={"User-Agent": f"GoblinQuant/{VERSION}"})
    with urlopen(request, timeout=45) as response:
        payload = response.read(MAX_BYTES + 1)
    if len(payload) > MAX_BYTES:
        raise history.HistoryError("Market response exceeds 16 MiB")
    return json.loads(payload)


def sync(db, now, fetch=download):
    # Commit the reservation before network I/O, even if the request later fails.
    with db:
        retry = db.execute("SELECT resume FROM history_control WHERE id=2").fetchone()
        if retry and retry[0]>now:
            return "rate_limited"
        updated = db.execute("""
            INSERT INTO polls VALUES(?,?) ON CONFLICT(market) DO UPDATE
            SET attempted_ms=excluded.attempted_ms WHERE polls.attempted_ms<=?
        """, (MARKET, now, now - HOUR))
        if not updated.rowcount:
            return "rate_limited"
    try:
        data = fetch()
    except HTTPError as exc:
        if exc.code==429:
            wait = history.retry_delay((exc.headers or {}).get("Retry-After",""),now)
            with db:
                db.execute("UPDATE polls SET attempted_ms=? WHERE market=?",(now+wait-HOUR,MARKET))
                db.execute("INSERT OR REPLACE INTO history_control VALUES(1,?)",(now+wait,))
        raise
    learned = max(now,time.time_ns()//1000000) if fetch is download else now
    return ingest(db, data, learned)


def utc(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat()


def status(db, now):
    poll = db.execute("SELECT attempted_ms FROM polls WHERE market=?", (MARKET,)).fetchone()
    result = {"market": MARKET, "next_poll_utc": utc(poll[0] + HOUR) if poll else None}
    timeline = db.execute("""
        SELECT source_ms, imported_ms, items, units, listings FROM snapshots
        WHERE market=? ORDER BY source_ms
    """, (MARKET,)).fetchall()
    if not timeline:
        return dict(result, state="empty")
    stamp, imported, items, units, listings = timeline[-1]
    age = now - stamp
    # Round elapsed time to the nearest hour to tolerate minor publication jitter.
    def missing(delta):
        return max(0, (delta + HOUR // 2) // HOUR - 1)

    gaps = [{"after_utc": utc(a[0]), "before_utc": utc(b[0]), "missing": missing(b[0]-a[0])}
            for a, b in zip(timeline, timeline[1:]) if missing(b[0]-a[0])]
    return dict(result, history=history.summary(db), state="fresh" if 0 <= age < STALE_AFTER else "stale",
                snapshot_utc=utc(stamp), imported_utc=utc(imported),
                age_minutes=age // 60_000, items=items, units=units, listings=listings,
                gaps=gaps, hours_since_snapshot=max(0, age // HOUR))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=DATABASE)
    parser.add_argument("command", choices=["sync", "status", "import", "scan", "paper"])
    parser.add_argument("file", nargs="?", type=Path)
    parser.add_argument("--optimistic", action="store_true", help="Use separate optimistic portfolio")
    args = parser.parse_args()
    if (args.command == "import") != bool(args.file):
        parser.error("Only import requires a JSON file")
    now = time.time_ns() // 1_000_000
    try:
        with closing(open_db(args.db)) as db:
            if args.command in ("scan", "paper"):
                scenario = "optimistic" if args.optimistic else "conservative"
                execute = args.command == "paper"
                report = trading.run(db, MARKET, now, STALE_AFTER, execute, scenario)
                trading.display(report, scenario, execute, utc)
                return
            if args.command == "sync":
                print(sync(db, now))
            elif args.command == "import":
                print(ingest(db, json.loads(args.file.read_bytes()), now))
            print(json.dumps(status(db, now), indent=2))
    except (OSError, sqlite3.Error, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"Market operation failed: {error}\n")


if __name__ == "__main__":
    main()
