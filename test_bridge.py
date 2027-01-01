import io
import json
from pathlib import Path
import tempfile
import unittest
from urllib.request import urlopen
import zipfile

import bridge
import dashboard
import goblinquant as g
import trading as tr
from test_goblinquant import T
from test_trading import snapshot


class BridgeTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/"test.sqlite"
        self.db = g.open_db(self.path)
        self.addCleanup(self.db.close)

    def test_expiry(self):
        g.ingest(self.db,snapshot(),T)
        for delta in (-1,g.STALE_AFTER):
            with self.assertRaises(ValueError):
                bridge.recommendations(self.path,T+delta)
        d=bridge.recommendations(self.path,T+g.STALE_AFTER-30000)["deals"][0]
        self.assertEqual(d["expires"],(T+g.STALE_AFTER)//1000)

    def test_reference_scan_does_not_change_trades(self):
        g.ingest(self.db,snapshot(count=10),T)
        tr.cycle(self.db,g.MARKET,T,g.STALE_AFTER)
        before=self.path.read_bytes()
        deals=bridge.recommendations(self.path,T)["deals"]
        self.assertEqual(len(deals),10)
        self.assertEqual(sum(d["cost"] for d in deals),1000000)
        self.assertEqual(self.path.read_bytes(),before)
        self.assertEqual(deals[0]["check"].split(":")[:2],["GQ3",g.MARKET])
        self.assertEqual(deals[0]["expires"],T//1000+600)

    def test_invalid_limits(self):
        for i,q,p in [(0,1,1),(1,0,1),(1,101,1000),(1,2,-1)]:
            with self.assertRaises(ValueError):
                bridge.encode(dict(item=i,quantity=q,price=p),T,T)

    def test_no_candidates(self):
        g.ingest(self.db,snapshot(price=1500),T)
        self.assertEqual(bridge.recommendations(self.path,T)["deals"],[])

    def test_packaged_download(self):
        g.ingest(self.db,snapshot(),T)
        app=dashboard.Dashboard(self.path,now=lambda:T,port=0)
        app.start(False)
        self.addCleanup(app.close)
        with urlopen(app.url+"/check-code",timeout=3) as r:
            self.assertEqual(json.load(r)["deals"][0]["price"],1000)
        with urlopen(app.url+"/GoblinQuant.zip",timeout=3) as r:
            self.assertEqual(r.headers.get_content_type(),"application/zip")
            with zipfile.ZipFile(io.BytesIO(r.read())) as z:
                self.assertEqual(z.namelist(),["GoblinQuant/"+s for s in
                    ("GoblinQuant.toc","Check.lua","References.lua","GoblinQuant.lua",
                     "ProbeLot.lua","ProbeMail.lua","Ledger.lua","Positions.lua","Probe.lua")])
                self.assertIn(b"## Interface: 16001",z.read(z.namelist()[0]))
                self.assertIn(g.VERSION.encode(),z.read(z.namelist()[0]))
                for n in z.namelist():
                    self.assertNotIn(b"__VERSION__",z.read(n))

    def test_batch_includes_resale_targets_and_checksum(self):
        g.ingest(self.db,snapshot(count=3),T)
        result=bridge.recommendations(self.path,T)
        body,check=result["batch"].rsplit(":",1)
        self.assertEqual(bridge.checksum(body),result["batch"])
        self.assertTrue(body.startswith("GQ3:eu-2-113:"))
        self.assertTrue(body.endswith("1:100:1000:1500:1000:1:0,2:100:1000:1500:1000:1:0,3:100:1000:1500:1000:1:0"))
        self.assertNotIn(",",result["deals"][0]["check"])
        self.assertEqual(result["deals"][0]["expires"],T//1000+600)

    def test_batch_rejects_duplicate_and_invalid_targets(self):
        d=dict(item=6889,quantity=133,price=749,target=1100)
        for entries in ([],[d,d],[dict(d,target=0)],[dict(d,target=200001)],[d]*257):
            with self.assertRaises(ValueError):
                bridge.batch(entries,T,T)

    def test_reference_scan_is_bounded_and_independent_of_wallet(self):
        g.ingest(self.db,snapshot(count=40),T)
        r=bridge.recommendations(self.path,T)
        self.assertEqual(len(r["deals"]),24)
        self.assertEqual(r["batch"].count(","),23)
        self.assertTrue(all(d["risk"]==1 and d["rate"]==0 for d in r["deals"]))

    def test_target_rate_uses_observed_volume_at_or_above_target(self):
        for h in range(10):
            g.ingest(self.db,snapshot(h,1500 if h==0 else 1000,100),T+h*g.HOUR)
        d=bridge.recommendations(self.path,T+9*g.HOUR)["deals"][0]
        self.assertEqual((d["ask"],d["rate"],d["risk"]),(1000,303,1))

    def test_invalid_plan(self):
        d=dict(item=6889,quantity=133,price=749,target=1100,ask=720,risk=0,rate=5000)
        for entries in ([],[d,d],[dict(d,ask=800)],[dict(d,risk=2)],[dict(d,rate=-1)],[d]*25):
            with self.assertRaises(ValueError):
                bridge.plan_code(entries,T,T)
