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
        self.app.poll()
        preview = self.request()
        headers = {"Origin": self.app.url, "X-GQ": "paper", "If-Match": preview["version"]}
        self.assertEqual(self.request("POST", **headers)["applied"], [1, 0])
        with self.assertRaises(HTTPError) as error:
            self.request("POST", **headers)
        self.assertEqual(error.exception.code, 409)
        self.assertEqual(self.app.report("optimistic")["preview"]["tied"], 0)

    def test_changed_price_rejected_atomically(self):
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
