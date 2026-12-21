"""Cross-check the schedule sweep against the full decision journal."""
from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

import archive_sweep
import goblinquant as g
import market_lab
import trading as tr
import visit_search as vs
from test_sessions import START,H
from test_trading import snapshot


class SearchTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/"test.sqlite"
        self.now = START+124*H
        with closing(g.open_db(self.path)) as db:
            for h in range(125):
                if h in (6,7,8,24,46,47,63,94):
                    continue
                stamp = START+h*H
                data = snapshot(price=1100,count=6)
                data["t"] = data["house"]["snapshot"] = stamp
                for i,item in enumerate(data["items"]):
                    if i:
                        item["name"] = f"Waylaid Crate: Test {i}"
                    price = 1500 if (h+i*5)%29 in (0,1,2) else 1100
                    item.update(sell=20+i*50,v=[100]*23+[50+i*10])
                    item["s"][-1] = item["o"][3] = price
                g.ingest(db,data,stamp+(H*3//4 if h%13==0 else 0))

    def test_match_reference_and_repeat(self):
        before = self.path.read_bytes()
        with closing(sqlite3.connect(":memory:",uri=True)) as db:
            window = vs.Window(db,self.path,self.now)
            for hours in [(20,), (9,20), (3,12,23), (20,21,22), (9,20)]:
                ref = market_lab.replay(self.path,168,20,self.now,vendor=True,sessions=hours,journal=False)
                run = window.compare(hours)
                self.assertEqual(run["visits"],ref["schedule"]["visits"])
                for name,account in run["accounts"].items():
                    for field,value in account.items():
                        self.assertEqual(value,ref["accounts"][name][field],(hours,name,field))
        self.assertEqual(before,self.path.read_bytes())

    def test_rank_counts_ties_no_data_and_fixed_extension(self):
        self.assertEqual([sum(len(p)==n for p in vs.PLANS) for n in (1,2,3)],[24,276,2024])
        def result(hours,value,visits=7):
            a=dict(capped=value,realized=0)
            return dict(hours=hours,visits=visits,missed=0,accounts=dict.fromkeys(tr.TRIAL,a))
        plans=[result([6],None),result([7],500,0),result([8],100),result([9],100),
               result([8,12],95,14),result([10,14],110,14),result([10,14,20],115,21),
               result([3,5,7],130,21)]
        one,two,three = vs.rank(plans)[tr.V3]
        self.assertEqual((one["hours"],one["ties"]),([8],2))
        self.assertEqual(two["extension"]["delta"],-5)
        self.assertEqual(three["hours"],[3,5,7])
        self.assertEqual(three["extension"]["delta"],5)

    def test_pause_resume_and_stages(self):
        base = archive_sweep.daily_portfolio(self.path,self.now)
        with patch.object(vs,"PLANS",vs.PLANS[:26]):
            vs.search(self.path,self.now,base,lambda:vs.latest(self.path,self.now) is not None)
            state = vs.latest(self.path,self.now)
            self.assertEqual(state["done"],24)
            self.assertIn("Best adaptive-v3 1x", "\n".join(vs.report(state)))
            self.assertIsNone(vs.latest(self.path,base["end"]-1))
            vs.search(self.path,self.now,base)
            self.assertEqual(vs.latest(self.path,self.now)["done"],26)
            with patch.object(vs.Window,"compare",side_effect=AssertionError):
                vs.search(self.path,self.now,base)

    def test_refuse_mismatched_results(self):
        base = archive_sweep.daily_portfolio(self.path,self.now)
        base["schedules"][0]["accounts"][tr.V3]["lost"] += 1
        with self.assertRaisesRegex(ValueError,"disagrees"):
            vs.search(self.path,self.now,base)
        self.assertIsNone(vs.latest(self.path,self.now))

    def test_upgrade_054_after_later_import(self):
        import history
        earlier = self.now-H
        old = archive_sweep.daily_portfolio(self.path,earlier)
        old.pop("asOf")  # 0.5.4 stored the source timestamp but no knowledge cutoff.
        with closing(sqlite3.connect(archive_sweep.path_for(self.path))) as db, db:
            db.execute("UPDATE portfolios SET summary=? WHERE day=?", (history.pack(old),old["day"]))
        before = self.path.read_bytes()
        new = archive_sweep.daily_portfolio(self.path,self.now)
        with patch.object(vs,"PLANS",((20,),(9,20),(9,14,20))):
            vs.search(self.path,self.now,new)
        self.assertEqual(new["asOf"],self.now)
        self.assertGreater(new["end"],old["end"])
        self.assertEqual(vs.latest(self.path,self.now)["done"],3)
        self.assertEqual(before,self.path.read_bytes())
        with patch("market_lab.replay",side_effect=AssertionError):
            self.assertEqual(archive_sweep.daily_portfolio(self.path,self.now+H),new)

    def test_audit_reproduction_and_counterfactuals(self):
        import visit_audit as audit
        with closing(sqlite3.connect(":memory:",uri=True)) as db:
            win = vs.Window(db,self.path,self.now)
            plan = win.compare([7,23])
            winner = dict(plan,**plan["accounts"][audit.BASE])
            result = audit.analyze(win,winner)
            self.assertEqual(win.compare([7,23]),plan)
            self.assertEqual(sum(b["realized"] for b in result["days"].values()),winner["realized"])
            self.assertEqual(sum(b["lost"] for b in result["items"]),winner["lost"])
            self.assertGreater(winner["lost"],0)
            self.assertTrue(result["excluded"])
            for name in audit.PEERS:
                self.assertEqual(sum(result["contributions"][name].values()),winner["capped"]-1000000)
            without = audit.Ledger(win.start,win.end)
            with patch.object(audit.Ledger,"finish",autospec=True) as finish:
                alt = win.compare([7,23],exclude=result["excluded"],ledger=without)
                ids = {x["item"] for x in finish.call_args.args[-1]}
                self.assertFalse(ids.intersection(result["excluded"]))
                self.assertEqual(alt["accounts"][audit.BASE],result["without"])
            self.assertNotEqual(result["stress"],result["accounts"][audit.BASE])
            with self.assertRaisesRegex(ValueError,"reproduce"):
                audit.analyze(win,dict(winner,capped=winner["capped"]+1))

    def test_upgrade_frozen_selection_and_forward_cutoff(self):
        import visit_audit as audit
        import paper_report
        base = archive_sweep.daily_portfolio(self.path,self.now)
        before = self.path.read_bytes()
        with patch.object(vs,"PLANS",((23,),(7,23),(5,7,23))):
            vs.search(self.path,self.now,base)
        audit.update(self.path,self.now,lambda:True)
        self.assertIsNone(audit.latest(self.path,self.now))
        audit.update(self.path,self.now)
        study = audit.latest(self.path,self.now)
        self.assertEqual(len(study["plans"]),3)
        self.assertIsNone(study["forward"])
        self.assertIn("Conservative audit",paper_report.render(self.path,self.now))
        self.assertEqual(before,self.path.read_bytes())
        with closing(g.open_db(self.path)) as db:
            for h in range(1,28):
                data = snapshot(price=1100)
                data["t"] = data["house"]["snapshot"] = self.now+h*H
                g.ingest(db,data,data["t"])
        with patch.object(vs,"latest",side_effect=AssertionError):
            audit.update(self.path,self.now+23*H)
            self.assertIsNone(audit.latest(self.path,self.now+23*H)["forward"])
            audit.update(self.path,self.now+27*H)
        later = audit.latest(self.path,self.now+27*H)
        self.assertEqual(study["plans"],later["plans"])
        self.assertEqual(later["forward"]["count"],24)
        self.assertEqual(later["forward"]["start"],self.now+H)
        self.assertEqual(later["forward"]["end"],self.now+24*H)
        self.assertEqual(len(later["forward"]["plans"]),5)
        self.assertIn("Forward 24h",paper_report.render(self.path,self.now+27*H))
