"""Offline checks for scheduled visits to the auction house."""
from datetime import datetime
import json
from pathlib import Path
import tempfile
import unittest
from urllib.request import Request, urlopen

import archive_sweep
import dashboard
import goblinquant as g
import market_lab as lab
import paper_report
import trading as tr
from test_trading import snapshot

H = g.HOUR
# 19:30 Berlin in winter, first 20:00 visit is half an hour later.
START = int(datetime.fromisoformat('2026-12-14T18:30+00:00').timestamp()*1000)


class Sessions(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/"test.sqlite"
        self.db = g.open_db(self.path)
        self.now = START
        self.addCleanup(self.db.close)

    def store(self, hour, price=1100, delay=0, sold=100):
        now = START+int(hour*H)
        data = snapshot(price=price,sold=sold)
        data["t"] = data["house"]["snapshot"] = now
        data["items"][0].update(sell=20,v=[100]*23+[sold])
        g.ingest(self.db,data,now+delay)
        self.now = now+delay

    def replay(self, hours=(20,)):
        return lab.replay(self.path,168,20,self.now,vendor=True,sessions=hours)

    def test_offline_partial_sale_without_new_buys(self):
        self.store(0)
        self.store(1,1500,sold=20)
        self.store(2)
        before = self.path.read_bytes()
        run = self.replay()
        self.assertEqual(run["schedule"],dict(hours=[20],visits=1,missed=0))
        v = run["accounts"][tr.V3]
        self.assertEqual((v["lots"],v["sold"],v["realized"]),(1,2,650))
        self.assertEqual(v["locked"],tr.deposit(20,v["bought"]-2))
        self.assertEqual(self.replay((9,))["accounts"][tr.V3]["lots"],0)
        self.assertEqual(before,self.path.read_bytes())
        self.assertEqual(len(run["curve"]),4*len(tr.TRIAL))

    def test_missed_visit_no_retroactive_purchase(self):
        self.store(0,delay=H//2+1)
        self.store(1)
        self.store(2)
        run = self.replay()
        self.assertEqual(run["schedule"]["missed"],1)
        self.assertTrue(all(a["lots"]==0 for a in run["accounts"].values()))

    def test_expired_listing_cannot_sell_or_repost_until_next_visit(self):
        self.store(0)
        self.store(1)
        self.store(25,1500,sold=500)
        self.store(26,1500,sold=500)
        run = self.replay()
        self.assertEqual(run["schedule"],dict(hours=[20],visits=1,missed=1))
        v = run["accounts"][tr.V3]
        self.assertEqual((v["sold"],v["locked"],v["reposts"]),(0,0,0))
        self.assertEqual(v["lost"],tr.deposit(20,v["bought"]))
        self.store(48,1500)
        self.store(49,1500,sold=500)
        v = self.replay()["accounts"][tr.V3]
        self.assertEqual((v["sold"],v["reposts"]),(v["bought"],1))
        self.assertEqual(v["lost"],tr.deposit(20,v["bought"]))

    def test_daily_reprice_after_24_hours(self):
        self.store(0)
        self.store(24,1200)
        self.store(25,1200,sold=500)
        v = self.replay()["accounts"][tr.V3]
        self.assertEqual(v["reposts"],1)
        self.assertEqual(v["sold"],v["bought"])
        self.assertEqual(v["realized"],40*v["sold"]-v["lost"])

    def test_two_visits_and_snapshot_at_visit(self):
        self.store(0.5)
        self.store(13)
        self.store(14)
        run = self.replay((9,20))
        self.assertEqual(run["schedule"],dict(hours=[9,20],visits=2,missed=0))
        curve = [p for p in run["curve"] if p["scenario"]==tr.V3]
        self.assertEqual(len(set(p["stamp"] for p in curve)),len(curve))
        self.assertNotEqual(run["audit"],self.replay()["audit"])

    def test_dst_repeated_hour_only_once_and_missing_spring_hour(self):
        for day,n in [('2026-10-25',1),('2026-03-29',0)]:
            start = int(datetime.fromisoformat(day+'T00:00+00:00').timestamp()*1000)
            rows = [(i,start+i*H,start+i*H) for i in range(4)]
            self.assertEqual(lab.session_plan(rows,[2])[1]["visits"],n)

    def test_invalid_settings(self):
        for hours in [(1,1),(24,),(-1,),(1,2,3,4)]:
            with self.assertRaises(ValueError):
                self.replay(hours)
        with self.assertRaises(ValueError):
            lab.replay(self.path,168,20,START,sessions=(9,))

    def test_dashboard_and_daily_report(self):
        for h in range(26):
            self.store(h)
        daily = archive_sweep.daily_portfolio(self.path,self.now)
        self.assertEqual([x["visits"] for x in daily["schedules"]],[2,3])
        self.assertIn("Session replay 09:00 + 20:00 Berlin",paper_report.render(self.path,self.now))
        app = dashboard.Dashboard(self.path,now=lambda:self.now,port=0)
        app.start(False)
        self.addCleanup(app.close)
        req = Request(app.url+"/lab/portfolio/168/20/0/0/9/20",method="POST",
                      headers={"Origin":app.url,"X-GQ":"paper"})
        with urlopen(req,timeout=5) as r:
            run = json.load(r)
        self.assertEqual(run["schedule"]["visits"],3)
        for key,a in daily["schedules"][1]["accounts"].items():
            for field,value in a.items():
                self.assertEqual(run["accounts"][key][field],value)
