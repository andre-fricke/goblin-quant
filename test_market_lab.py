import json
import tempfile
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import dashboard
import goblinquant as g
import market_lab as lab
import trading as tr
from test_goblinquant import T
from test_trading import snapshot


class MarketLabTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/"test.sqlite"
        self.db = g.open_db(self.path)
        self.addCleanup(self.db.close)

    def store(self, hour, price=1000, sold=100, delay=0):
        self.now = T+hour*g.HOUR+delay
        g.ingest(self.db,snapshot(hour,price,sold),self.now)

    def test_replay_matches_live_after_accounting_for_deposits(self):
        expected = {}
        for h in range(32):
            self.store(h,1500 if h%9==8 else 1000)
            tr.cycle(self.db,g.MARKET,self.now,g.STALE_AFTER)
            accounts = tr.comparison(self.db,g.MARKET,self.now)["trial"]["accounts"]
            for name,a in accounts.items():
                expected[self.now,name] = a["equity"]+a["lost"]
        before = self.path.read_bytes()
        replay = lab.replay(self.path,72,20,self.now)
        self.assertEqual(expected,{(d["stamp"],d["scenario"]):d["equity"] for d in replay["curve"]})
        for name,a in accounts.items():
            self.assertEqual(a["cash"]+a["locked"]+a["lost"],replay["accounts"][name]["cash"])
            for key in ("realized","equity"):
                self.assertEqual(a[key]+a["lost"],replay["accounts"][name][key])
            for field in ("sold","unrealized","tied"):
                self.assertEqual(a[field],replay["accounts"][name][field])
        self.assertEqual(before,self.path.read_bytes())

    def test_no_future_prices_or_fills(self):
        self.store(0)
        self.store(1)
        end = self.now
        before = lab.replay(self.path,24,20,end)
        self.store(2,1500,1000)
        self.assertEqual(lab.replay(self.path,24,20,end),before)
        later = lab.replay(self.path,24,20,self.now)
        self.assertEqual(later["curve"][len(tr.TRIAL):],before["curve"])
        self.assertEqual(later["accounts"]["week-conservative"]["realized"],42500)

    def test_warmup_and_custom_roi(self):
        for h in range(30):
            self.store(h)
        r = lab.replay(self.path,24,20,self.now)
        self.assertEqual(r["start"],T+6*g.HOUR)
        self.assertEqual(r["accounts"]["adaptive"]["bought"],20)
        self.assertEqual(r["accounts"]["adaptive"]["age"],23)
        for a in lab.replay(self.path,24,50,self.now)["accounts"].values():
            self.assertEqual(a["equity"],1000000)
            self.assertEqual(a["bought"],0)

    def test_stale_and_late_imports(self):
        self.store(0)
        self.store(1,1500,1000,2*g.HOUR)
        self.store(4)
        self.store(3,1500,1000,g.HOUR+1)
        self.store(6)
        r = lab.replay(self.path,24,20,self.now)
        self.assertEqual((r["count"],r["missing"],r["excluded"]),(3,4,2))
        self.assertEqual(r["accounts"]["week-optimistic"]["sold"],0)

    def test_insufficient_or_invalid(self):
        self.store(0)
        for window,roi in [(24,20),(25,20),(24,-1),(24,101)]:
            with self.assertRaises(ValueError):
                lab.replay(self.path,window,roi,self.now)
        with self.assertRaises(ValueError):
            lab.item_history(self.path,-2,24)
        self.assertEqual(lab.item_history(self.path,1,24)["spread"],0.0)
        self.assertEqual(lab.item_history(self.path,1,24)["coverage"],24)

    def test_timing_uses_distinct_days_and_positive_volume(self):
        points = [(T+h*g.HOUR,1000+h,0 if h==0 else 20) for h in (0,24,48)]
        row = lab.timing(points)[0]
        self.assertEqual((row["days"],row["buy"],row["sell"]),(3,1024,None))
        self.assertIsNone(lab.timing(points[:1]*5)[0]["buy"])

    def test_no_price_no_valuation(self):
        self.store(0)
        self.store(1)
        with self.db:
            self.db.execute("UPDATE quotes SET ask_copper=NULL WHERE snapshot_id=2")
        a = lab.replay(self.path,24,20,self.now)["accounts"]["week-conservative"]
        self.assertIsNone(a["equity"])
        self.assertIsNone(lab.item_history(self.path,1,24)["points"][-1][1])

    def test_dashboard_endpoints(self):
        self.store(0)
        self.store(1)
        app = dashboard.Dashboard(self.path,now=lambda:self.now,port=0)
        app.start(False)
        self.addCleanup(app.close)
        for route in ["/lab.js","/lab/items","/lab/item/1/24"]:
            with urlopen(app.url+route,timeout=3) as r:
                self.assertEqual(r.status,200)
        url = app.url+"/lab/replay/24/20"
        with self.assertRaises(HTTPError) as err:
            urlopen(Request(url,method="POST"),timeout=3)
        self.assertEqual(err.exception.code,403)
        req = Request(url,method="POST",headers={"Origin":app.url,"X-GQ":"paper"})
        with urlopen(req,timeout=3) as r:
            self.assertEqual(json.load(r)["count"],2)
        with app.replay_lock, self.assertRaises(HTTPError) as err:
            urlopen(req,timeout=3)
        self.assertEqual(err.exception.code,409)
