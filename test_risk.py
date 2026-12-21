"""Regression cases for the two risk-aware paper portfolios."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import goblinquant as g
import history
import market_lab
import risk
import trading as tr
from test_goblinquant import T
from test_history import detail
from test_trading import snapshot


class RiskTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/"test.sqlite"
        self.db = g.open_db(self.path)
        self.addCleanup(self.db.close)

    def store(self, hour, vendor, count=1):
        data = snapshot(hour,1100,100,count)
        for i,item in enumerate(data["items"]):
            item.update(name=f"Waylaid Crate: Item {i}" if i else "Purple Lotus",
                        v=[100]*24,sell=vendor)
        g.ingest(self.db,data,data["t"])
        return data["t"]

    def test_partial_loss_and_rounding(self):
        deal = dict(name="Fadeleaf",quantity=3,profit=300)
        result = risk.estimate(deal,[3,1],lambda n:tr.deposit(11,n))
        self.assertEqual(result["expectedNet"],(400-13-19)//3)
        self.assertEqual(result["fullExitPct"],33)
        self.assertEqual(result["expectedLoss"],11)

    def test_crates_and_group_cap(self):
        self.store(0,20,16)
        def plan(s):
            return tr.run(self.db,g.MARKET,T,g.STALE_AFTER,False,s)
        a,b = plan(tr.V3),plan(tr.CRATES)
        self.assertIn("Herbs",[x["group"] for x in a["deals"]])
        self.assertEqual(b["skipped"]["outside crate strategy"],1)
        self.assertTrue(b["deals"])
        self.assertTrue(all(x["group"]=="Waylaid Crates" for x in b["deals"]))
        self.assertLessEqual(sum(x["cost"] for x in b["deals"]),20*tr.GOLD)
        self.assertIn("group exposure",b["skipped"])
        tr.cycle(self.db,g.MARKET,T,g.STALE_AFTER)
        self.assertFalse(plan(tr.CRATES)["deals"])

    def test_costly_deposit(self):
        self.store(0,1000)
        plan = tr.run(self.db,g.MARKET,T,g.STALE_AFTER,False,tr.V3)
        self.assertEqual(plan["skipped"],{"deposit risk":1})
        self.assertTrue(tr.run(self.db,g.MARKET,T,g.STALE_AFTER,False,tr.V2)["deals"])

    def test_market_replay_reconciles_with_paper(self):
        for h in (0,1,25):
            now = self.store(h,20,3)
            tr.cycle(self.db,g.MARKET,now,g.STALE_AFTER)
        before = self.path.read_bytes()
        result = market_lab.replay(self.path,72,20,now,vendor=True)
        self.assertEqual(before,self.path.read_bytes())
        self.assertEqual(result["missing"],23)
        saved = tr.comparison(self.db,g.MARKET,now)["trial"]["accounts"]
        for key,a in result["accounts"].items():
            self.assertGreater(a["lost"],0,key)
            for field in ("cash","realized","locked","lost","capped","cohorts"):
                self.assertEqual(saved[key][field],a[field],(key,field))
            for buckets in a["cohorts"].values():
                self.assertEqual(sum(b["capped"] for b in buckets.values()),a["capped"]-1000000)

    def test_history_prefix_future_and_retry(self):
        history.store(self.db,1,detail(),T,2)
        self.assertEqual(self.db.execute("SELECT count(*) FROM hourly_detail").fetchone()[0],4)
        bad = detail()
        bad["series"]["t"][-1] += 1000
        with self.assertRaises(history.HistoryError):
            history.store(self.db,1,bad,T,2)
        self.store(0,1)
        history.queue(self.db,T,[2])
        with patch("goblinquant.detail",side_effect=TimeoutError):
            history.backfill(self.db,T,g.detail,lambda:T)
        now = self.store(1,1)
        history.queue(self.db,now,[3])
        self.assertEqual(history.reserve(self.db,now)[1],2)
        self.db.execute("UPDATE history_queue SET status='download TimeoutError' WHERE stamp=? AND item=2",(now,))
        now = self.store(2,1)
        history.queue(self.db,now,[4])
        self.assertEqual(history.reserve(self.db,now)[1],4)

    def test_daily_study_and_restart(self):
        import archive_sweep
        import paper_report
        self.store(0,20)
        self.assertIsNone(archive_sweep.daily_portfolio(self.path,T))
        for hour in range(1,25):
            now = self.store(hour,20)
        result = archive_sweep.daily_portfolio(self.path,now)
        self.assertEqual(result["count"],25)
        self.assertIsNone(archive_sweep.portfolio_result(self.path,T))
        self.assertIn("Shared market replay",paper_report.render(self.path,now))
        with patch("market_lab.replay",side_effect=AssertionError):
            self.assertEqual(archive_sweep.daily_portfolio(self.path,now),result)

    def test_cutoff_gap_and_unpriced_inventory(self):
        history.store(self.db,1,detail(),T,48)
        self.assertEqual(risk.capacity(self.db,1,1500,T,T-1),[])
        self.assertEqual(risk.capacity(self.db,1,1500,T,T),[184,184])
        self.assertEqual(risk.capacity(self.db,1,1501,T,T),[0,0])
        lot = dict(name="Item",opened=T,remaining=2,cost=10,realized=-1,lost=1,cappedNet=None)
        self.assertIsNone(risk.cohorts([lot])["group"]["Other"]["capped"])

    def test_upgrade_v2_unchanged(self):
        self.store(0,20,2)
        with patch.object(tr,"TRIAL",tr.TRIAL[:4]):
            tr.cycle(self.db,g.MARKET,T,g.STALE_AFTER)
        self.assertFalse(tr.cycle(self.db,g.MARKET,T,g.STALE_AFTER))
        now = self.store(1,20,2)
        tr.cycle(self.db,g.MARKET,now,g.STALE_AFTER)
        accounts = tr.comparison(self.db,g.MARKET,now)["trial"]["accounts"]
        self.assertEqual(accounts[tr.V2]["start"],T)
        for key in (tr.V3,tr.CRATES):
            self.assertEqual(accounts[key]["start"],now)
            self.assertEqual(accounts[key]["runs"],1)
