"""Regression tests for the 0.5.1 private simulation report."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import diagnostics
import exchange
import goblinquant as g
import history
import market_lab
import paper_report
from test_goblinquant import T
from test_history import detail
from test_trading import snapshot

H = g.HOUR


class ReportingTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/"test.sqlite"
        self.db = g.open_db(self.path)
        self.addCleanup(self.db.close)
        g.ingest(self.db,snapshot(count=2),T)

    def test_partial_exposure_and_forecasts(self):
        with self.db:
            self.db.execute("INSERT INTO paper_cycles VALUES(?,?,'adaptive',?,0,0,0,0,0)",
                            (g.MARKET,T+48*H,T+48*H))
            self.db.execute("INSERT INTO decisions(strategy,stamp,payload) VALUES('adaptive',?,?)",
                            (T,history.pack(dict(buys=[dict(item=i,etaHours=6) for i in (1,2)]))))
            for item,hour in [(1,2),(1,8),(2,4)]:
                self.db.execute("INSERT INTO paper_fills VALUES(?,'adaptive',?,?,?,?)",
                                (g.MARKET,item,T,T+hour*H,10000))
        lots = [dict(opened=T,item=i,quantity=2,remaining=i-1,cost=(i-1)*10000,flags=[]) for i in (1,2)]
        stats = diagnostics.performance(self.db,"adaptive",dict(lots=lots,realized=-124),T+80*H)
        self.assertEqual(stats["capitalHours"],62)
        self.assertEqual(stats["copperPerGoldHour"],-2)
        self.assertEqual(stats["slow"],[10000,10000,0])
        self.assertEqual(stats["unsold"],0)
        self.assertEqual(stats["latest"],[dict(item=2,hours=42,capital=10000)])
        self.assertEqual((stats["forecastHours"],stats["actualHours"],stats["errorHours"]),(6,8,2))

    def test_empty_and_untouched(self):
        with self.db:
            self.db.execute("INSERT INTO paper_cycles VALUES(?,?,'adaptive',?,0,0,0,0,0)",
                            (g.MARKET,T,T))
        a = dict(lots=[],realized=0)
        self.assertIsNone(diagnostics.performance(self.db,"adaptive",a,T)["copperPerGoldHour"])
        a["lots"].append(dict(item=1,opened=T-72*H,quantity=2,remaining=2,cost=10000))
        s = diagnostics.performance(self.db,"adaptive",a,T)
        self.assertEqual(s["slow"],[10000]*3)
        self.assertEqual(s["unsold"],10000)
        self.assertIn("Slow #1 | 72.0h | no fills",paper_report.performance_lines(s,True)[2])

    def test_late_study_export_once(self):
        worker = exchange.Exchange()
        history.queue(self.db,T,[1])
        history.backfill(self.db,T,lambda *_:detail(),lambda:T)
        with patch("exchange.upload") as put:
            worker.run(self.path,None,lambda:"key")
            self.assertNotIn(b"API replay",put.call_args.args[2])
            market_lab.automatic_study(self.path,T)
            worker.run(self.path,None,lambda:"key")
            worker.run(self.path,None,lambda:"key")
            self.assertEqual(put.call_count,2)
            self.assertIn(b"API replay #1",put.call_args.args[2])
            self.assertNotIn(b"payload",put.call_args.args[2])
            self.assertEqual(paper_report.studies(self.path,T-1),[])

    def test_diagnostics_survive_later_success(self):
        worker = exchange.Exchange()
        history.queue(self.db,T,[1,2])
        bad = detail()
        bad["series"]["sure"][0]=101
        with patch("exchange.upload") as put:
            worker.run(self.path,None,lambda:"key")
            history.backfill(self.db,T,lambda *_:bad,lambda:T)
            history.backfill(self.db,T+360000,lambda *_:detail(item=2),lambda:T+360000)
            worker.run(self.path,None,lambda:"key")
            self.assertEqual(put.call_count,2)
            data = put.call_args.args[2]
            self.assertIn(b"Item API error #1",data)
            self.assertIn(b"Inconsistent sales split",data)
            self.assertIn(b"#2 ok",data)

    def test_no_download_secrets(self):
        history.queue(self.db,T,[1])
        def fail(*args):
            raise ValueError("private-url")
        history.backfill(self.db,T,fail,lambda:T)
        body=paper_report.render(self.path,T)
        self.assertIn("download ValueError",body)
        self.assertNotIn("private-url",body)

    def test_corrupt_journal_keeps_report_available(self):
        self.path.with_name("test.sqlite.replays.sqlite3").write_bytes(b"malformed")
        self.assertIn("studies unavailable",paper_report.render(self.path,T))
