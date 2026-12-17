import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import goblinquant as g
import trading as tr
from test_goblinquant import T
from test_trading import snapshot


class TrialTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/"test.db"
        self.db = g.open_db(self.path)
        self.addCleanup(lambda: self.db.close())

    def tick(self, hour, price=1000, sold=100, run=True):
        self.now = T+hour*g.HOUR
        g.ingest(self.db, snapshot(hour, price, sold), self.now)
        if run:
            self.assertTrue(tr.cycle(self.db, g.MARKET, self.now, g.STALE_AFTER))

    def trial(self):
        return tr.comparison(self.db, g.MARKET, self.now)["trial"]

    def adaptive(self):
        return self.trial()["accounts"]["adaptive"]

    def warm(self):
        for hour in range(6):
            self.tick(hour, run=False)
        self.tick(6)

    def test_update_and_restart(self):
        self.tick(0)
        with self.db:
            for table in ("paper_cycles","paper_positions","paper_marks"):
                self.db.execute(f"DELETE FROM {table} WHERE scenario NOT IN ('conservative','optimistic')")
        self.db.close()
        self.db = g.open_db(self.path)
        self.assertFalse(tr.cycle(self.db,g.MARKET,T,g.STALE_AFTER))
        self.assertIsNone(self.trial()["start"])
        self.tick(1,1500)
        self.assertEqual(self.trial()["start"],self.now)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM paper_positions").fetchone()[0],2)
        for a in self.trial()["accounts"].values():
            self.assertEqual(a["cash"],1000000)
        with self.assertRaises(ValueError):
            tr.run(self.db,g.MARKET,self.now,g.STALE_AFTER,True,"adaptive")

    def test_age_fee_and_partial(self):
        self.warm()
        self.assertEqual(self.adaptive()["bought"],20)
        self.tick(7,1501,20)
        a = self.adaptive()
        self.assertEqual((a["sold"],a["holding"],a["age"]),(2,1,1))
        self.assertEqual(a["equity"],1000000+850+18*425)
        self.assertEqual(a["lots"][0]["unrealized"],18*425)

    def test_exit_needs_later_volume(self):
        self.warm()
        self.tick(30,700)
        self.assertEqual(self.adaptive()["lots"][0]["target"],1053)
        self.tick(78,600)
        self.assertEqual(self.adaptive()["sold"],0)
        self.tick(79,600,0)
        self.assertEqual(self.adaptive()["sold"],0)
        self.tick(80,600,200)
        self.assertEqual(self.adaptive()["realized"],-8602)
        self.assertEqual(self.adaptive()["tied"],0)

    def test_continuous_comparison_with_gap_and_restart(self):
        for hour in [0,*range(7,220)]:
            self.tick(hour,1500)
        self.db.close()
        self.db = g.open_db(self.path)
        self.tick(220,1500)
        trial = self.trial()
        self.assertEqual(trial["start"],T)
        self.assertEqual(trial["runs"],215)
        self.assertEqual(set(trial),{"start","runs","accounts","history","exits"})
        self.assertEqual(len(trial["history"]),tr.HISTORY_LIMIT*len(tr.TRIAL))
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM paper_marks").fetchone()[0],215*len(tr.TRIAL))

    def test_trend_volatility_and_warmup(self):
        for i,p in enumerate([1500,1500,1500,1000,1000,1000]):
            self.tick(i,p)
        self.assertFalse(self.adaptive()["lots"])
        self.tick(6)
        self.assertFalse(self.adaptive()["lots"])
        self.tick(7)
        self.assertFalse(self.adaptive()["lots"])

    def test_long_medians_and_risk_cap(self):
        row = (1,"Item",1000,None,100,1600,10000,23,1500)
        for h in range(721):
            if h in (6,168,720):
                limits = tr.adaptive_limits(self.db,g.MARKET,T+h*g.HOUR,row,tr.Rules())
                self.assertEqual(limits["limit"],50000 if h==6 else 100000)
                self.assertEqual("7" in limits["medians"],h>=168)
                self.assertEqual("30" in limits["medians"],h==720)
            self.tick(h,1350,500,False)
        self.assertEqual(tr.adjusted(row,tr.Rules(),800000,limits)["target"],1350)

    def test_unpriced_is_unknown(self):
        self.warm()
        with self.db:
            self.db.execute("UPDATE quotes SET ask_copper=NULL")
        self.assertIsNone(self.adaptive()["equity"])
        self.assertIsNone(self.adaptive()["unrealized"])
