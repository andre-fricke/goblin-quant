"""Offline migration, outcome calibration, sizing and local sweep tests."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import adaptive_v2
import archive_sweep
import goblinquant as g
import history
import paper_report
import trading as tr
from test_goblinquant import T
from test_history import detail
from test_trading import snapshot


class V2Tests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/"test.sqlite"
        self.db = g.open_db(self.path)
        self.addCleanup(self.db.close)

    def test_existing_trial_no_retroactive_trades(self):
        g.ingest(self.db,snapshot(price=1500,sold=200),T)
        with patch.object(tr,"TRIAL",tr.TRIAL[:3]):
            tr.cycle(self.db,g.MARKET,T,g.STALE_AFTER)
        before = self.db.execute("SELECT * FROM paper_marks ORDER BY scenario").fetchall()
        self.assertFalse(tr.cycle(self.db,g.MARKET,T,g.STALE_AFTER))
        report = paper_report.render(self.path,T)
        self.assertIn("Adaptive V2",report)
        self.assertEqual(self.db.execute("SELECT count(*) FROM paper_positions WHERE scenario=?", (tr.V2,)).fetchone()[0],0)
        g.ingest(self.db,snapshot(1,price=1100),T+g.HOUR)
        tr.cycle(self.db,g.MARKET,T+g.HOUR,g.STALE_AFTER)
        self.assertEqual(before,self.db.execute("SELECT * FROM paper_marks WHERE stamp=? ORDER BY scenario",(T,)).fetchall())
        v = tr.comparison(self.db,g.MARKET,T+g.HOUR)["trial"]["accounts"][tr.V2]
        self.assertEqual((v["start"],v["runs"]),(T+g.HOUR,1))
        self.assertEqual(v["cash"]+v["tied"]+v["locked"],1000000)
        self.assertGreater(v["bought"],0)
        self.assertEqual(v["model"]["etaFactorPct"],100)

    def test_v2_retains_sudden_drop_guard(self):
        g.ingest(self.db,snapshot(price=1500,sold=200),T)
        g.ingest(self.db,snapshot(1,price=1000),T+g.HOUR)
        for scenario in tr.ADAPTIVE:
            if scenario == tr.CRATES:
                self.db.execute("UPDATE items SET name='Waylaid Crate: Test'")
                self.db.commit()
            plan = tr.run(self.db,g.MARKET,T+g.HOUR,g.STALE_AFTER,False,scenario)
            self.assertEqual(plan["skipped"].get("sudden price drop"),1)

    def test_open_lots_and_no_lookahead(self):
        g.ingest(self.db,snapshot(count=8),T)
        deals = [dict(item=i,etaHours=4,cost=10000) for i in range(1,9)]
        with self.db:
            self.db.execute("INSERT INTO decisions(strategy,stamp,decided,payload) VALUES('adaptive',?,?,?)",
                            (T,T,history.pack(dict(buys=deals))))
            for d in deals:
                self.db.execute("INSERT INTO paper_positions VALUES(?,'adaptive',?,?,1,10000,15000,5,?,1,0)",
                                (g.MARKET,d["item"],T,T))
                self.db.execute("INSERT INTO paper_fills VALUES(?,'adaptive',?,?,?,?)",
                                (g.MARKET,d["item"],T,T+25*g.HOUR,10000))
        def factor(hour):
            now = T+hour*g.HOUR
            return adaptive_v2.calibration(self.db,g.MARKET,now,now)
        self.assertEqual(factor(23)["calibrationLots"],0)
        self.assertEqual(factor(26),dict(etaFactorPct=200,calibrationLots=8))
        self.db.execute("UPDATE paper_fills SET stamp=?",(T+6*g.HOUR,))
        self.assertEqual(factor(26)["etaFactorPct"],125)

    def test_calendar_and_surge_do_not_mutate_baseline(self):
        base = dict(calendar={},medians={"7":100},contextRisk=False,cap=100,rateMilli=2000)
        model = dict(etaFactorPct=200,calibrationLots=8)
        self.assertEqual(adaptive_v2.size(base,model)["cap"],24)
        self.assertEqual(adaptive_v2.size(base,model,130)["cap"],12)
        event = dict(base,calendar={"event":{"median":None}})
        self.assertEqual(adaptive_v2.size(event,model)["cap"],12)
        self.assertEqual(base["cap"],100)
        self.assertNotIn("etaFactorPct",base)

    def test_daily_studies_are_isolated_and_resumable(self):
        g.ingest(self.db,snapshot(count=3),T)
        for i in (1,2,3):
            history.store(self.db,i,detail(48 if i<3 else 12,item=i),T,720)
        before = self.path.read_bytes()
        self.assertTrue(archive_sweep.next_item(self.path,T))
        self.assertEqual(archive_sweep.progress(self.path,T)["done"],1)
        self.assertTrue(archive_sweep.next_item(self.path,T))
        self.assertFalse(archive_sweep.next_item(self.path,T))
        stats = archive_sweep.progress(self.path,T)
        self.assertEqual((stats["valid"],stats["eligible"]),(2,2))
        self.assertEqual(set(stats["accounts"]),set(tr.TRIAL))
        self.assertIn("Daily archive sweep",paper_report.render(self.path,T))
        self.assertEqual(before,self.path.read_bytes())
        self.assertIsNone(archive_sweep.progress(self.path,T+history.DAY))
