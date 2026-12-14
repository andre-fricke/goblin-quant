import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import goblinquant as g

T = 1797282273000


def sample(t=T):
    # Synthetic overview with shuffled columns, an extension and an unlisted item.
    return {
        "house": {"key": "eu-2-113", "region": "eu", "grp": 1, "house": 113,
                  "ruleset": 2, "ruleset_name": "Normal", "faction": "horde",
                  "snapshot": t, "items": 2, "units": 12, "listings": 3},
        "t": t,
        "f": ["extra", "listed", "ask2", "ask", "listings", "depth5", "median", "vol24"],
        "items": [{"id": 1, "name": "Example", "o": [0, 12, 125, 100, 3, 5, 125, 8]},
                  {"id": 2, "name": None, "o": [0, 0, None, None, 0, None, None, None]}],
    }


class MarketTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "market.sqlite3"
        self.reopen()

    def reopen(self):
        if hasattr(self, "db"):
            self.db.close()
        self.db = g.open_db(self.path)
        self.addCleanup(self.db.close)

    def test_roundtrip(self):
        self.assertEqual(g.status(self.db, T)["state"], "empty")
        self.assertEqual(g.ingest(self.db, sample(), T), "imported")
        self.reopen()
        self.assertEqual(g.ingest(self.db, sample(), T+1), "duplicate")
        quotes = self.db.execute("SELECT item_id, ask_copper, units, listings, "
                                 "estimated_sold_24h FROM quotes ORDER BY item_id")
        self.assertEqual(quotes.fetchall(), [(1, 100, 12, 3, 8), (2, None, 0, 0, None)])

    def test_resume_and_out_of_order(self):
        g.sync(self.db, T, sample)
        self.reopen()
        later = T + 6*g.HOUR
        self.assertEqual(g.status(self.db, later)["state"], "stale")
        g.sync(self.db, later, lambda: sample(later))
        report = g.status(self.db, later)
        self.assertEqual(report["state"], "fresh")
        self.assertEqual(report["gaps"][0]["missing"], 5)
        g.ingest(self.db, sample(T+g.HOUR), later)
        report = g.status(self.db, later)
        self.assertEqual(report["gaps"][0]["missing"], 4)
        self.assertEqual(report["snapshot_utc"], g.utc(later))

    def test_stale_on_arrival(self):
        g.ingest(self.db, sample(), T + 2*g.HOUR)
        self.assertEqual(g.status(self.db, T + g.STALE_AFTER)["state"], "stale")

    def test_rate_limit_survives_failure(self):
        def offline():
            raise OSError("offline")
        with self.assertRaises(OSError):
            g.sync(self.db, T, offline)
        self.reopen()
        self.assertEqual(g.sync(self.db, T + g.HOUR - 1, offline), "rate_limited")
        self.assertEqual(g.sync(self.db, T + g.HOUR, sample), "imported")

    def test_market_and_totals(self):
        for key, value in [("grp", 2), ("region", "us"), ("faction", "alliance"),
                           ("house", 114), ("key", "eu-2-114"), ("units", 13),
                           ("items", 1), ("listings", 4), ("snapshot", T-1)]:
            data = sample()
            data["house"][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                g.ingest(self.db, data, T)
        self.assertEqual(g.status(self.db, T)["state"], "empty")

    def test_invalid_columns_and_prices(self):
        for invalid in [0, -1, 1.5, True, None, "100"]:
            data = sample()
            data["items"][0]["o"][3] = invalid
            with self.assertRaises(ValueError):
                g.ingest(self.db, data, T)
        data = sample()
        data["f"][3] = "unknown"
        with self.assertRaises(ValueError):
            g.ingest(self.db, data, T)
        with self.assertRaises(ValueError):
            g.ingest(self.db, sample(T+g.HOUR), T)

    def test_atomic_write(self):
        self.db.execute("CREATE TRIGGER fail BEFORE INSERT ON quotes WHEN NEW.item_id=2 "
                        "BEGIN SELECT RAISE(ABORT,'test'); END")
        with self.assertRaises(sqlite3.IntegrityError):
            g.ingest(self.db, sample(), T)
        for table in ("snapshots", "items", "quotes"):
            self.assertEqual(self.db.execute(f"SELECT count(*) FROM {table}").fetchone()[0], 0)

    @patch("goblinquant.urlopen")
    def test_download(self, request):
        import json
        request.return_value.__enter__.return_value.read.return_value = json.dumps(sample()).encode()
        self.assertEqual(g.sync(self.db, T), "imported")
        self.assertEqual(request.call_args.args[0].full_url, "https://auctionhouse.tk.gg/api/m/eu-2-113")
