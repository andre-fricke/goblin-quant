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
        dict(id=i+1, sell=0, name=f"Item {i+1}", s=[1500]*23+[price], v=[0]*23+[sold],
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
        self.assertEqual(first["cash"], 20*tr.GOLD+992)
        self.assertEqual([d["quantity"] for d in first["deals"]], [100]*7+[99])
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
        self.assertEqual(result["realized"], -1)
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

    def deposit_tick(self, hour, price=1000, sold=20, vendor=375, execute=True):
        data = snapshot(hour, price, sold)
        data["items"][0]["sell"] = vendor
        self.store(data)
        return self.report(hour, execute)

    def test_stack_rounding_and_unknown_prices(self):
        self.assertEqual([tr.deposit(375,24),tr.deposit(4,20),tr.deposit(3,3),
                          tr.deposit(0,100),tr.deposit(4,0)], [5400,48,5,1,0])
        self.assertFalse(self.deposit_tick(0,vendor=None)["deals"])
        self.assertFalse(self.deposit_tick(1,vendor=-1)["deals"])
        self.assertEqual(self.deposit_tick(2,vendor=0)["locked"],1)

    def test_partial_refund_expiry_restart_and_close(self):
        p = self.deposit_tick(0)
        self.assertEqual((p["cash"],p["locked"],p["realized"]),(877500,22500,0))
        p = self.deposit_tick(1,1500)
        self.assertEqual(p["sales"][0]["refund"],450)
        self.assertEqual((p["locked"],p["realized"]),(22050,850))
        preview = self.deposit_tick(24,execute=False)
        self.assertEqual(preview["lost"],22050)
        self.assertEqual(self.db.execute("SELECT lost FROM paper_deposits").fetchone()[0],0)
        p = self.report(24)
        self.assertEqual((p["lost"],p["locked"],p["realized"]),(22050,22050,-21200))
        self.db.close()
        self.db = g.open_db(self.path)
        self.addCleanup(self.db.close)
        self.assertFalse(self.report(24)["listings"])
        p = self.deposit_tick(25,1500,1000)
        self.assertEqual((p["cash"],p["locked"],p["realized"]),(1020450,0,20450))
        a = tr.comparison(self.db,g.MARKET,T+25*g.HOUR)["accounts"]["conservative"]
        self.assertEqual(a["equity"],1020450)
        self.assertEqual(a["lots"][0]["realized"],20450)

    def test_expiry_counts_only_paid_listings(self):
        self.deposit_tick(0)
        for h in (24,48,72,96):
            p = self.deposit_tick(h)
            self.assertEqual(p["lost"],min(h//24,3)*22500)
            self.assertEqual(p["locked"],22500 if h<72 else 0)
            self.assertFalse(p["sales"])
        self.assertEqual(p["positions"][0]["action"],"REVIEW")

    def test_legacy_positions_start_at_upgrade_not_at_purchase(self):
        self.deposit_tick(0)
        with self.db:
            self.db.execute("DELETE FROM paper_deposits")
        p = self.deposit_tick(30)
        self.assertEqual((p["lost"],p["locked"]),(0,22500))
        self.assertEqual(self.deposit_tick(53)["lost"],0)
        self.assertEqual(self.deposit_tick(54)["lost"],22500)

    def test_reserve_blocks_repost_and_sale(self):
        self.deposit_tick(0,vendor=10000)
        p = self.deposit_tick(24,1500,1000)
        self.assertEqual((p["lost"],p["locked"],p["cash"]),(600000,0,300000))
        self.assertEqual(p["positions"][0]["action"],"WAIT DEPOSIT")
        self.assertEqual(p["listings"][-1]["reason"],"reserve")
        self.assertFalse(self.deposit_tick(25,1500,1000)["sales"])

    def test_missing_quote_still_expires(self):
        self.deposit_tick(0)
        other = snapshot(50,1500)
        other["items"][0]["id"] = 2
        self.store(other)
        p = self.report(50)
        self.assertEqual((p["lost"],p["locked"]),(22500,22500))
        self.assertEqual(p["listings"][0]["stamp"],T+24*g.HOUR)
        self.assertEqual(p["listings"][1]["stamp"],T+50*g.HOUR)

    def test_all_portfolios_reconcile_and_log(self):
        import history
        for hour in range(6):
            self.store(snapshot(hour))
        for hour in (6,30):
            data = snapshot(hour)
            data["items"][0]["sell"] = 375
            self.store(data)
            self.assertTrue(tr.cycle(self.db,g.MARKET,data["t"],g.STALE_AFTER))
            self.assertFalse(tr.cycle(self.db,g.MARKET,data["t"],g.STALE_AFTER))
        for scenario in tr.SCENARIOS+tr.TRIAL:
            p = tr.portfolio(self.db,g.MARKET,scenario,data["t"],tr.Rules())
            self.assertEqual(p["cash"]+p["tied"]+p["locked"],1000000+p["realized"])
            version, payload = self.db.execute("""SELECT version,payload FROM decisions
                WHERE strategy=? ORDER BY seq DESC LIMIT 1""",(scenario,)).fetchone()
            self.assertEqual(version,tr.ENGINE)
            audit = history.unpack(payload)
            if scenario in (tr.V3,tr.CRATES):
                self.assertEqual((p["lost"],p["tied"]),(0,0))
            else:
                self.assertGreater(p["lost"],0)
            self.assertEqual(audit["lost"],p["lost"])
            self.assertEqual(audit["realized"],-p["lost"])
