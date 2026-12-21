"""Fixed-window replay, status and time-boundary regressions."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest

import bridge
import exchange
import goblinquant as g
import trading as tr
import validation as v
from test_trading import snapshot,T

H = g.HOUR


class ValidationTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)/"test.sqlite"
        self.db=g.open_db(self.path)
        self.addCleanup(self.db.close)

    def store(self,h,vendor=20,name="Fadeleaf",delay=0,price=1100):
        data=snapshot(h,price,100,1)
        data["items"][0].update(name=name,v=[100]*24,sell=vendor)
        g.ingest(self.db,data,T+h*H+delay)

    def cycle(self,h=0):
        tr.cycle(self.db,g.MARKET,T+h*H,g.STALE_AFTER)

    def test_waiting_empty_and_stale(self):
        bridge.set_source(self.path,tr.V3)
        def state(now=T):
            return bridge.price_status(self.path,now)["state"]
        self.assertEqual(state(),"stale")
        self.store(0,1000)
        self.assertEqual(state(),"pending")
        def ref():
            exchange.references(self.path,self.path.parent,T,tr.V3)
            return (self.path.parent/"References.lua").read_text()
        self.assertIn('referenceState="pending"',ref())
        self.cycle()
        self.assertEqual(state(),"empty")
        self.assertIn('referenceState="emptyV3"',ref())
        self.assertEqual(state(T+g.STALE_AFTER),"stale")
        bridge.set_source(self.path,"general")
        self.assertEqual(state(),"ready")

    def test_badge_uses_committed_purchases(self):
        bridge.set_source(self.path,tr.V3)
        self.store(0)
        self.cycle()
        self.assertEqual(bridge.price_status(self.path,T)["badge"],"🟢 1")
        self.assertFalse(tr.run(self.db,g.MARKET,T,g.STALE_AFTER,False,tr.V3)["deals"])
        self.store(1)
        self.cycle(1)
        self.assertEqual(bridge.price_status(self.path,T+H)["badge"],"⚪")

    def test_fixed_weeks_and_point_in_time_names(self):
        self.store(0)
        self.cycle()
        v.update(self.path,T)
        self.assertEqual(v.latest(self.path,T)["hours"],0)
        for h in range(1,169):
            if h!=9:
                self.store(h,delay=g.STALE_AFTER if h==15 else 0)
        now=T+168*H
        v.update(self.path,now,lambda:True)
        self.assertEqual(v.latest(self.path,now)["hours"],0)
        v.update(self.path,now)
        first=v.latest(self.path,now)["weeks"][0]
        self.assertEqual(first["missing"],2)
        self.assertEqual(first["largest"],"Herbs")
        for s in v.PAIR:
            self.assertEqual(first["accounts"][s]["without"],1000000)
        for h in range(169,337):
            self.store(h,name="Root Tea")
        before=self.path.read_bytes()
        v.update(self.path,T+336*H)
        result=v.latest(self.path,T+336*H)
        self.assertEqual(result["weeks"][0],first)
        self.assertEqual(v.replay(self.path,first["start"],168,lambda:False)["largest"],"Herbs")
        second=result["weeks"][1]
        self.assertEqual(second["start"],first["start"]+168*H)
        self.assertEqual(second["missing"],0)
        self.assertEqual(result["verdict"],"Provisional")
        self.assertEqual(before,self.path.read_bytes())
        self.assertTrue(v.report(result))

    def test_week_two_resets_capital(self):
        self.store(0)
        self.cycle()
        for h in (1,167,168,169,335,336):
            self.store(h,price=1100 if h<168 else 1500)
        v.update(self.path,T+336*H)
        a,b=v.latest(self.path,T+336*H)["weeks"]
        self.assertGreater(a["accounts"][tr.V3]["buys"],0)
        self.assertEqual(b["accounts"][tr.V3]["capped"],1000000)
        self.assertEqual(b["accounts"][tr.V3]["realized"],0)
        self.assertEqual(b["accounts"][tr.V3]["buys"],0)

    def test_missing_last_hour_does_not_carry_forward_equity(self):
        self.store(0)
        self.cycle()
        self.store(24)
        v.update(self.path,T+24*H)
        w=v.latest(self.path,T+24*H)["weeks"][0]
        self.assertEqual(w["missing"],23)
        self.assertIsNone(w["accounts"][tr.V3]["capped"])

    def test_partial_and_late(self):
        lots={(1,T):(300,12),(2,T):(100,24),(3,T+70*H):(100,None)}
        fills={(1,T):[(T+10*H,100),(T+73*H,200)],(2,T):[(T+24*H,100)]}
        d=v.measures(lots,fills,T+75*H)
        self.assertEqual(d["residual"],200)
        self.assertEqual(d["exits"]["72"],[1,2])
        self.assertEqual((d["missed"],d["due"],d["unknown"],d["openLate"]),(1,2,1,1))
        self.assertEqual(d["errorHours"],30.5)

    def test_guardrails(self):
        a=dict(capped=100,realized=1,residual=2,drawdown=4,exits={"72":[10,15]})
        w=dict(hours=168,missing=16,accounts={tr.V2:a,tr.V3:dict(a,capped=110)})
        self.assertEqual(v.verdict([w,w]),"V3 meets paper criteria")
        for key,value in (("drawdown",5),("residual",3),("realized",0),("capped",100)):
            b=deepcopy(w)
            b["accounts"][tr.V3][key]=value
            self.assertEqual(v.verdict([w,b]),"Keep observing both")
        self.assertEqual(v.verdict([w,dict(w,missing=17)]),"Provisional")
        a["drawdown"]=None
        self.assertEqual(v.verdict([w,w]),"Provisional")
