"""Regression cases for 0.5 portfolio diagnostics and archive studies."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import diagnostics
import goblinquant as g
import history as h
import market_lab
import paper_report
import trading as tr
from test_goblinquant import T
from test_history import detail
from test_trading import snapshot

H = g.HOUR


class QualityTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/"test.sqlite"
        self.db = g.open_db(self.path)
        self.addCleanup(self.db.close)

    def portfolio(self):
        return tr.comparison(self.db, g.MARKET, T)["trial"]["accounts"]["adaptive"]

    def lot(self, item=1, left=22, vendor=10):
        self.db.execute("""INSERT INTO paper_positions VALUES
            (?,'adaptive',?,?,33,1300,1670,5,?,?,?)""",
            (g.MARKET,item,T,T,left,(33-left)*1586))
        self.db.execute("""INSERT INTO paper_deposits VALUES
            (?,'adaptive',?,?,?,?,?,0)""",
            (g.MARKET,item,T,vendor,T,tr.deposit(vendor or 0,left)))

    def test_water_breathing_partial_fee_and_vendor(self):
        g.ingest(self.db,snapshot(price=8000),T)
        with self.db:
            self.lot()
        a = self.portfolio()
        self.assertEqual(a["unrealized"],138600)
        self.assertEqual(a["equity"]-a["capped"],22*(7600-1586))
        self.assertEqual(a["capped"],1000000+33*286)
        self.assertEqual(a["liquidation"],a["cash"]+220)
        self.assertIn("Ask spike ≥2× 24h median",a["lots"][0]["flags"])
        self.assertIn("Capped",paper_report.render(self.path,T))

    def test_decline_zero_vendor_and_unknown(self):
        g.ingest(self.db,snapshot(price=800),T)
        self.lot(vendor=0)
        a = self.portfolio()
        self.assertEqual(a["capped"],a["equity"])
        self.assertEqual(a["liquidation"],a["cash"])
        self.db.execute("UPDATE quotes SET ask_copper=NULL")
        self.db.execute("UPDATE paper_deposits SET vendor=NULL")
        a = self.portfolio()
        self.assertIsNone(a["capped"])
        self.assertIsNone(a["liquidation"])

    def test_mature_windows_and_partial_fills(self):
        g.ingest(self.db,snapshot(count=2),T)
        self.lot(1,0)
        self.lot(2,22)
        for i,k,v in [(1,4,13000),(1,24,29900),(2,2,14300)]:
            self.db.execute("INSERT INTO paper_fills VALUES(?,'adaptive',?,?,?,?)",
                            (g.MARKET,i,T,T+k*H,v))
        self.db.execute("INSERT INTO paper_cycles VALUES(?,?,'adaptive',?,0,0,0,0,0)",
                        (g.MARKET,T+24*H,T+24*H))
        first,second,_ = diagnostics.exits(self.db,T+96*H)
        self.assertEqual((first["percent"],first["medianHours"]),(50,24))
        self.assertIsNone(second["percent"])

    def test_empty_hour_and_tail_repair(self):
        g.ingest(self.db,snapshot(),T)
        d = detail()
        for field in ("ask","ask2","listed","listings","depth5"):
            d["series"][field][0] = None if field.startswith("ask") else 0
        for seq in d["series"].values():
            seq.pop()
        h.store(self.db,1,d,T,720)
        self.assertIsNone(self.db.execute("SELECT ask FROM hourly_detail ORDER BY t LIMIT 1").fetchone()[0])
        g.ingest(self.db,snapshot(6),T+6*H)
        h.queue(self.db,T+6*H,[1])
        self.assertEqual(h.reserve(self.db,T+6*H)[2],7)

    def test_safe_failure_reason(self):
        g.ingest(self.db,snapshot(),T)
        h.queue(self.db,T,[1])
        h.backfill(self.db,T,lambda *_:detail(item=2),lambda:T)
        self.assertEqual(h.summary(self.db)["last"],"#1 Wrong history market or item")
        self.assertEqual(h.summary(self.db)["items"],0)

    def test_auto_study_isolated_and_reused(self):
        g.ingest(self.db,snapshot(),T)
        h.queue(self.db,T,[1])
        h.backfill(self.db,T,lambda *_:detail(),lambda:T)
        before = self.path.read_bytes()
        result = market_lab.automatic_study(self.path,T)
        self.assertEqual(result["count"],48)
        self.assertEqual(set(result["accounts"]),set(tr.TRIAL))
        with patch("market_lab.replay",side_effect=AssertionError):
            self.assertEqual(market_lab.automatic_study(self.path,T),result)
        self.assertEqual(before,self.path.read_bytes())
        self.assertIsNone(market_lab.automatic_study(self.path,T+2*H))

    def test_event_comparison_only_after_observation(self):
        d = detail(168)
        since = T-80*H
        for i,t in enumerate(d["series"]["t"]):
            if t >= since:
                d["series"]["ask"][i]=800
        h.store(self.db,1,d,T,720)
        self.db.execute("INSERT INTO calendars VALUES(?,?)",(T+1,h.pack([["event",since,T+H]])))
        self.assertEqual(diagnostics.signals(self.db,1,T,T,800),[])
        self.assertEqual(diagnostics.signals(self.db,1,T,T+1,800),["Event prices depressed"])

    def test_market_replay_respects_knowledge_cutoff(self):
        for i in range(2):
            g.ingest(self.db,snapshot(i),T+i*H)
        before = market_lab.replay(self.path,24,20,T+H)
        h.store(self.db,1,detail(),T+2*H,720)
        self.assertEqual(market_lab.replay(self.path,24,20,T+2*H),before)

    def test_dashboard_and_cached_api_study(self):
        import json
        from urllib.request import urlopen
        import dashboard
        g.ingest(self.db,snapshot(),T)
        tr.cycle(self.db,g.MARKET,T,g.STALE_AFTER)
        h.queue(self.db,T,[1])
        app = dashboard.Dashboard(self.path,now=lambda:T,port=0)
        app.start(False)
        self.addCleanup(app.close)
        with patch("goblinquant.detail",return_value=detail(168)) as fetch:
            app.enrich()
            app.enrich()
            fetch.assert_called_once_with(1,720)
        with urlopen(app.url+"/api/adaptive",timeout=3) as response:
            data = json.load(response)
            self.assertEqual(data["study"]["count"],168)
            self.assertIn("capped",data["automation"]["trial"]["accounts"]["adaptive"])
        with urlopen(app.url+"/lab/item/1/168",timeout=3) as response:
            data = json.load(response)
            self.assertEqual(len(data["evidence"]),len(data["points"]))

    def test_accounting_over_four_days_all_portfolios(self):
        import random
        rng = random.Random(42)
        for hour in range(97):
            if hour in (8,9,47):
                continue
            data = snapshot(hour, rng.choice([900,1050,1500,1650]),rng.randrange(100),3)
            for i,it in enumerate(data["items"]):
                it["sell"] = i*13
            now = T+hour*H
            g.ingest(self.db,data,now)
            self.assertTrue(tr.cycle(self.db,g.MARKET,now,g.STALE_AFTER))
            self.assertFalse(tr.cycle(self.db,g.MARKET,now,g.STALE_AFTER))
            for key in tr.TRIAL+tr.SCENARIOS:
                p = tr.portfolio(self.db,g.MARKET,key,now,tr.Rules())
                a = tr.valuation(self.db,g.MARKET,key,now,p["cash"])
                self.assertEqual(sum(lot["realized"] for lot in a["lots"]),p["realized"])
                self.assertEqual(a["equity"],1000000+p["realized"]+a["unrealized"])
                self.assertLessEqual(a["capped"],a["equity"])
                self.assertGreaterEqual(p["cash"],tr.Rules().reserve)
