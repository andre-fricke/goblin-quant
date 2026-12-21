"""A fixed market where the general list includes a bad deposit risk."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import bridge
import exchange
import goblinquant as g
import trading as tr
from test_trading import snapshot,T


class PriceCheckTests(unittest.TestCase):
    def setUp(self):
        clock = patch("exchange.time.time",return_value=T//1000+6000)
        clock.start()
        self.addCleanup(clock.stop)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.path = self.root/"market.sqlite3"
        self.db = g.open_db(self.path)
        self.addCleanup(self.db.close)
        data = snapshot(0,1100,100,2)
        for i,item in enumerate(data["items"]):
            item.update(v=[100]*24,sell=1000 if i else 20)
        g.ingest(self.db,data,T)
        tr.cycle(self.db,g.MARKET,T,g.STALE_AFTER)

    def test_reference(self):
        general = bridge.checks(self.path,T)
        self.assertEqual(len(general["deals"]),2)
        bridge.set_source(self.path,"adaptive-v3")
        p = bridge.checks(self.path,T)
        self.assertEqual([x["item"] for x in p["deals"]],[1])
        self.assertTrue(p["batch"].startswith("GQ4:"))
        exchange.references(self.path,self.root,T,"adaptive-v3")
        self.assertIn(p["batch"],(self.root/"References.lua").read_text())
        self.assertFalse(tr.run(self.db,g.MARKET,T,g.STALE_AFTER,False,tr.V3)["deals"])
        with self.assertRaises(ValueError):
            bridge.checks(self.path,T+g.STALE_AFTER)

    def line(self,qty=20,price=1100,state=6,age=10,budget=1000000,top=None):
        stamp = T//1000
        key = bridge.decision_plan(self.db,T)["decision"]
        observed = stamp+1 if state not in (2,3) else 0
        high = (price if qty else 0) if top is None else top
        return (f"AH2:{g.MARKET}:{stamp}:{stamp+age}:0:{budget}:20:10:5:20:5:1:"
                f"{key}:71427:{stamp+600}:{stamp+1},1:{observed}:1100:{price}:1500:"
                f"{qty}:{qty*price}:{qty*(1425-price)}:0:{state}:{high}")

    def result(self,**kwargs):
        scan = exchange.parse_scan(self.line(**kwargs))
        exchange.reconcile(self.db,scan)
        self.assertEqual(sum(scan["comparison"]["counts"].values()),1)
        return scan["comparison"]["deals"][0]

    def test_supply_limits(self):
        self.assertEqual(self.result()["result"],"full")
        self.assertEqual(self.result(qty=2,budget=50000)["result"],"partial")
        self.assertEqual(self.result(qty=0,price=1200,state=7)["reason"],"above limit")
        self.assertEqual(self.result(qty=0,price=0,state=4)["result"],"unavailable")
        for bad in (dict(qty=21),dict(price=1101),dict(top=1200),dict(budget=100000)):
            self.assertEqual(self.result(**bad)["result"],"unchecked")
        with self.assertRaises(ValueError):
            exchange.parse_scan(self.line(budget=1000))

    def test_missing_evidence(self):
        for state,why in ((1,"excluded"),(2,"timeout"),(3,"incomplete")):
            self.assertEqual(self.result(qty=0,price=0,state=state)["reason"],why)
        self.assertEqual(self.result(age=600)["reason"],"expired")
        with self.assertRaises(ValueError):
            exchange.parse_scan(self.line().replace(g.MARKET,"eu-2-999"))
        scan = exchange.parse_scan(self.line())
        scan["decision"]+=10
        exchange.reconcile(self.db,scan)
        self.assertNotIn("comparison",scan)
        scan = exchange.parse_scan(self.line())
        plan = bridge.decision_plan(self.db,T)
        plan["deals"].extend(dict(plan["deals"][0],item=n) for n in range(2,26))
        with patch("bridge.decision_plan",return_value=plan):
            exchange.reconcile(self.db,scan)
        self.assertEqual(scan["comparison"]["counts"]["unchecked"],24)
        self.assertEqual(plan["deals"][1]["reason"],"missing row")
        self.assertEqual(plan["deals"][-1]["reason"],"list limit")

    def test_import_twice(self):
        root = self.root/"_forever_"
        (root/"Interface/AddOns").mkdir(parents=True)
        file = root/"WTF/Account/Test/SavedVariables/GoblinQuant.lua"
        file.parent.mkdir(parents=True)
        file.write_text('GoblinQuantScans = {\n'+(f'"{self.line()}",\n'*2)+'}\n')
        self.assertEqual(len(exchange.scans(root)),1)
        worker = exchange.Exchange()
        for _ in range(2):
            self.assertIn("1 scans",worker.run(self.path,root,None)[0])
        import json
        latest = json.loads(self.db.execute("SELECT latest FROM ah_checks").fetchone()[0])
        self.assertEqual(latest["counts"]["full"],1)
        self.assertEqual(latest["paperAvailable"],800000)
        self.assertEqual(latest["build"],71427)
        bridge.set_source(self.path,tr.V3)
        worker.run(self.path,root,None)
        self.assertIn("GQ4:",(exchange.folder(root)/"References.lua").read_text())
        bridge.set_source(self.path,"general")
        worker.run(self.path,root,None)
        self.assertIn("GQ3:",(exchange.folder(root)/"References.lua").read_text())

    def test_http_selection(self):
        import json
        from urllib.request import Request,urlopen
        import dashboard
        app = dashboard.Dashboard(self.path,now=lambda:T,port=0)
        app.start(False)
        self.addCleanup(app.close)
        headers = {"Origin":app.url,"X-GQ":"paper"}
        with urlopen(Request(app.url+"/ah-source/adaptive-v3",method="POST",headers=headers)) as r:
            self.assertEqual(json.load(r)["source"],tr.V3)
        with urlopen(app.url+"/check-code") as r:
            self.assertEqual(json.load(r)["batch"],bridge.checks(self.path,T)["batch"])
