import tempfile
import unittest
from pathlib import Path

import goblinquant as g
import trading as tr
from test_goblinquant import T, sample


def snapshot(hour=0, price=1000, sold=20, count=1):
    data = sample(T + hour*g.HOUR)
    data["house"].update(items=count, units=count*100, listings=count*10)
    data["items"] = [
        dict(id=i+1, name=f"Item {i+1}", s=[1500]*23+[price], v=[0]*23+[sold],
             o=[0, 100, None, price, 10, 100, 1600, 1000])
        for i in range(count)]
    return data


class TradingTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "paper.sqlite"
        self.db = g.open_db(self.path)
        self.addCleanup(self.db.close)

    def store(self, data):
        return g.ingest(self.db, data, data["t"])

    def report(self, hour=0, execute=True, scenario="conservative"):
        return tr.run(self.db, g.MARKET, T+hour*g.HOUR, g.STALE_AFTER, execute, scenario)

    def test_budget_and_idempotence(self):
        self.store(snapshot(count=10))
        preview = self.report(execute=False)
        self.assertEqual(preview["cash"], 100*tr.GOLD)
        self.assertEqual(len(preview["deals"]), 8)
        first = self.report()
        self.assertEqual(first["cash"], 20*tr.GOLD)
        self.assertTrue(all(d["cost"] == 10*tr.GOLD for d in first["deals"]))
        self.assertEqual(first["realized"], 0)
        self.db.close()
        self.db = g.open_db(self.path)
        self.addCleanup(self.db.close)
        again = self.report()
        self.assertFalse(again["deals"])
        self.assertEqual(again["positions"], first["positions"])

    def test_partial_and_full_sales(self):
        self.store(snapshot())
        self.report()
        self.store(snapshot(1, 1500, 20))
        partial = self.report(1)
        self.assertEqual(partial["sales"][0]["quantity"], 2)
        self.assertEqual(partial["realized"], 850)
        self.assertEqual(partial["tied"], 98000)
        self.assertFalse(self.report(1)["sales"])
        self.store(snapshot(2, 1600, 1000))
        final = self.report(2)
        self.assertEqual(final["cash"], 1042500)
        self.assertEqual(final["realized"], 42500)
        self.assertFalse(final["positions"])

    def test_scenario_isolation_and_missing_turnover(self):
        self.store(snapshot())
        self.report()
        self.report(scenario="optimistic")
        self.store(snapshot(1, 1500, None))
        self.assertFalse(self.report(1)["sales"])
        self.assertEqual(self.report(1, scenario="optimistic")["realized"], 42500)
        self.assertEqual(self.report(1)["tied"], 100000)

    def test_no_fill_below_target_or_after_deadline(self):
        self.store(snapshot())
        self.report()
        self.store(snapshot(1, 1499))
        self.store(snapshot(73, 1800))
        result = self.report(73)
        self.assertEqual(result["positions"][0]["action"], "REVIEW")
        self.assertEqual(result["realized"], 0)
        self.assertEqual(result["tied"], 100000)

    def test_stale_and_future(self):
        self.assertEqual(self.report()["reason"], "no snapshots")
        self.store(snapshot())
        for hour in (-1, 2):
            self.assertTrue(self.report(hour)["reason"])
            self.assertFalse(self.report(hour)["positions"])

    def test_rejection_reasons(self):
        data = snapshot(count=6)
        items = data["items"]
        items[0]["s"] = [None]*23+[1000]
        items[1]["o"][5] = None
        items[2]["o"][7] = 9
        items[3]["nc"] = 1
        items[4]["o"][6] = 1200
        items[5]["o"][5] = 1
        self.store(data)
        report = self.report()
        self.assertFalse(report["deals"])
        self.assertEqual(len(report["skipped"]), 6)

    def test_depth_volume_and_fee_rounding(self):
        data = snapshot()
        data["items"][0]["o"] = [0, 100, 1010, 1000, 10, 75, 1499, 400]
        self.store(data)
        pick = self.report()["deals"][0]
        self.assertEqual((pick["quantity"], pick["price"]), (40, 1050))
        self.assertEqual(pick["profit"], (1424-1050)*40)

    def test_backfill_and_reference(self):
        data = snapshot()
        self.store(data)
        self.db.execute("DELETE FROM signals")
        self.db.commit()
        self.assertFalse(self.report()["deals"])
        self.assertEqual(self.store(data), "duplicate")
        self.assertEqual(self.report()["deals"][0]["reference"], 1500)

    def test_later_imports_do_not_change_entry_target(self):
        self.store(snapshot())
        self.report()
        self.store(snapshot(2, 1500, 20))
        self.store(snapshot(1, 1000, 900))
        result = self.report(2)
        self.assertEqual(result["positions"][0]["target"], 1500)
        self.assertEqual(result["sales"][0]["stamp"], T+2*g.HOUR)

    def test_preview_rolls_back_settlement(self):
        self.store(snapshot())
        self.report()
        self.store(snapshot(1, 1500, 20))
        preview = self.report(1, execute=False)
        self.assertEqual(preview["realized"], 850)
        self.assertEqual(self.db.execute("SELECT remaining FROM paper_positions").fetchone()[0], 100)
        self.assertEqual(self.report(1)["sales"], preview["sales"])

    def test_inconsistent_embedded_history(self):
        data = snapshot()
        data["items"][0]["s"][-1] = 9999
        self.store(data)
        self.assertFalse(self.report()["deals"])
