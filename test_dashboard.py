import json
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import Mock
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import dashboard
import goblinquant as g
from test_goblinquant import T
from test_trading import snapshot


class DashboardTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = Path(tmp.name) / "market.sqlite"
        self.now = T
        self.fetch = Mock(return_value=snapshot())
        self.app = dashboard.Dashboard(self.db, self.fetch, lambda: self.now)
        self.app.start(background=False)
        self.addCleanup(self.app.close)

    def test_wake_and_restart(self):
        self.assertTrue(self.app.poll())
        self.assertFalse(self.app.poll())
        self.now += 6*g.HOUR
        self.fetch.return_value = snapshot(6)
        self.assertTrue(self.app.poll())
        self.assertEqual(self.fetch.call_count, 2)
        new = dashboard.Dashboard(self.db, self.fetch, lambda: self.now)
        self.addCleanup(new.server.server_close)
        self.assertFalse(new.poll())
        report = new.report("conservative")
        self.assertEqual(report["market"]["gaps"][0]["missing"], 5)

    def test_failed_import_preserves_prices(self):
        self.app.poll()
        self.now += g.HOUR
        self.fetch.side_effect = OSError("offline")
        with self.assertLogs(level="ERROR"):
            self.app.poll()
        report = self.app.report("conservative")
        self.assertIn("Import failed", report["error"])
        self.assertEqual(report["preview"]["stamp"], T)
        self.now += 31*60_000
        self.assertFalse(self.app.report("conservative")["preview"]["deals"])
        self.assertFalse(self.app.poll())

    def request(self, method="GET", **headers):
        url = self.app.url + "/api/conservative"
        with urlopen(Request(url, method=method, headers=headers), timeout=5) as response:
            return json.load(response)

    def test_confirmation_and_replay(self):
        self.app.automate(False)
        self.app.poll()
        preview = self.request()
        headers = {"Origin": self.app.url, "X-GQ": "paper", "If-Match": preview["version"]}
        self.assertEqual(self.request("POST", **headers)["applied"], [1, 0])
        with self.assertRaises(HTTPError) as error:
            self.request("POST", **headers)
        self.assertEqual(error.exception.code, 409)
        self.assertEqual(self.app.report("optimistic")["preview"]["tied"], 0)

    def test_changed_price_rejected_atomically(self):
        self.app.automate(False)
        self.app.poll()
        version = self.app.report("conservative")["version"]
        self.now += g.HOUR
        self.fetch.return_value = snapshot(1, 1100)
        self.app.poll()
        with closing(g.open_db(self.db)) as db:
            with self.assertRaises(dashboard.trading.PreviewChanged):
                dashboard.trading.run(db, g.MARKET, self.now, g.STALE_AFTER, True, expected=version)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM paper_positions").fetchone()[0], 0)

    def test_loopback_only(self):
        self.assertEqual(self.app.server.server_address[0], "127.0.0.1")
        for method, headers in [("POST", {}), ("POST", {"Origin": "https://example.org", "X-GQ":"paper"}),
                                ("GET", {"Host": "example.org"})]:
            with self.assertRaises(HTTPError) as error:
                self.request(method, **headers)
            self.assertEqual(error.exception.code, 403)

    def test_assets_and_empty_portfolio(self):
        for route in ["/", "/app.js", "/style.css"]:
            with urlopen(self.app.url+route, timeout=5) as response:
                self.assertEqual(response.status, 200)
                body = response.read()
                self.assertTrue(body)
                if route == "/":
                    self.assertIn(f"GoblinQuant {g.VERSION}".encode(), body)
                    self.assertNotIn(b"__VERSION__", body)
        self.assertEqual(self.request()["market"]["state"], "empty")

    def test_auto_different_fills_without_browser(self):
        self.app.poll()
        self.now += g.HOUR
        self.fetch.return_value = snapshot(1, 1500, 20)
        self.app.poll()
        self.assertFalse(self.app.automate())
        with closing(g.open_db(self.db)) as db:
            report = dashboard.trading.comparison(db, g.MARKET, self.now)
        self.assertEqual(len(report["history"]), 4)
        self.assertEqual(report["accounts"]["conservative"]["realized"], 850)
        self.assertEqual(report["accounts"]["optimistic"]["realized"], 42500)
        self.assertEqual(report["accounts"]["conservative"]["tied"], 98000)

    def test_pause_resume_and_restart(self):
        def toggle(action):
            headers = {"Origin": self.app.url, "X-GQ": "paper"}
            with urlopen(Request(self.app.url+"/auto/"+action, method="POST", headers=headers),
                         timeout=5) as response:
                self.assertEqual(response.status, 200)
        toggle("pause")
        self.app.poll()
        app = dashboard.Dashboard(self.db, self.fetch, lambda: self.now)
        self.addCleanup(app.server.server_close)
        self.assertFalse(app.automate())
        self.assertFalse(self.request()["automation"]["enabled"])
        toggle("start")
        self.assertEqual(len(self.request()["automation"]["history"]), 2)
        self.assertFalse(app.automate())
        toggle("pause")
        self.assertEqual(self.request()["preview"]["tied"], 100000)

    def test_existing_manual_portfolio_preserved(self):
        self.app.automate(False)
        self.app.poll()
        self.app.report("conservative", self.request()["version"])
        self.app.automate(True)
        summary = self.request()["automation"]
        self.assertEqual([x["buys"] for x in summary["history"]], [0,1])
        self.assertEqual(summary["accounts"]["conservative"]["tied"], 100000)

    def test_atomic_cycle_rollback_and_retry(self):
        with closing(g.open_db(self.db)) as db:
            g.ingest(db, snapshot(), T)
            db.execute("CREATE TRIGGER broken BEFORE INSERT ON paper_cycles "
                       "WHEN NEW.scenario='optimistic' BEGIN SELECT RAISE(ABORT,'test'); END")
            with self.assertLogs(level="ERROR"):
                self.app.process()
            self.assertTrue(self.app.paper_error)
            for table in ("paper_cycles", "paper_positions"):
                self.assertEqual(db.execute(f"SELECT count(*) FROM {table}").fetchone()[0], 0)
            db.execute("DROP TRIGGER broken")
        self.assertTrue(self.app.automate())
        self.assertIsNone(self.app.paper_error)

    def test_stale_and_duplicate_auto(self):
        self.now += 3*g.HOUR
        self.app.poll()
        self.assertFalse(self.request()["automation"]["history"])
        self.now += g.HOUR
        self.fetch.return_value = snapshot(4)
        self.app.poll()
        self.now += g.HOUR
        self.app.poll()
        self.assertEqual(len(self.request()["automation"]["history"]), 2)

    def test_week_of_snapshots(self):
        with closing(g.open_db(self.db)) as db:
            for hour in range(169):
                now = T + hour*g.HOUR
                g.ingest(db, snapshot(hour, 1500 if hour % 2 else 1000, 1000), now)
                self.assertTrue(dashboard.trading.cycle(db, g.MARKET, now, g.STALE_AFTER))
            stats = dashboard.trading.comparison(db, g.MARKET, now)
            self.assertEqual(len(stats["history"]), 336)
            for account in stats["accounts"].values():
                self.assertEqual(account["realized"], 84 * 42500)
                self.assertEqual(account["cash"]+account["tied"], 1000000+account["realized"])
