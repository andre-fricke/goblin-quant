"""Offline regression cases for the Forever hybrid archive."""
from contextlib import closing
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from urllib.error import HTTPError

import goblinquant as g
import history as h
import market_lab as lab
import trading as tr
from test_goblinquant import T
from test_trading import snapshot

H = g.HOUR


def detail(n=48, end=T, item=1):
    series = dict(t=[end-i*H for i in reversed(range(n))])
    values = [1500,1600,200,30,100,1600,100,150000,1500,1500,110,5,5,70]
    for k,v in zip(h.HOURLY,values):
        series[k]=[v]*n
    series['ask'][-1]=1000
    day=end//h.DAY*h.DAY
    return dict(house=snapshot()['house']|{'snapshot':end},item={'id':item},
                series=series,f=h.HOURLY[::-1],book=[[1000,1,1]],trades=[[end,1500,5,2]],
                daily=dict(f=h.DAILY,rows=[[day-i*h.DAY,100,200,80,130,20,2600,40,23,10]
                                         for i in (2,1,0)]))


class HistoryTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)/'market.sqlite3'
        self.db=g.open_db(self.path)
        self.addCleanup(self.db.close)

    def test_first_overview_and_decision_audit(self):
        data=snapshot(price=1100)
        data['items'][0]['v']=[100]*24
        g.ingest(self.db,data,T)
        tr.cycle(self.db,g.MARKET,T,g.STALE_AFTER)
        version,blob=self.db.execute("SELECT version,payload FROM decisions WHERE strategy='adaptive'").fetchone()
        audit=h.unpack(blob)
        self.assertEqual(version,tr.ENGINE)
        self.assertEqual(audit['params']['capital'],1000000)
        self.assertEqual(audit['buys'][0]['observations'],23)
        self.assertEqual(audit['buys'][0]['quantity'],20)
        self.assertFalse(tr.cycle(self.db,g.MARKET,T,g.STALE_AFTER))
        self.assertEqual(self.db.execute("SELECT count(*) FROM decisions").fetchone()[0],len(tr.SCENARIOS+tr.TRIAL))

    def test_gap_is_not_a_paper_snapshot(self):
        g.ingest(self.db,snapshot(),T)
        data=snapshot(6)
        data['items'][0]['s'][-3]=None
        data['items'][0]['v'][-3]=None
        g.ingest(self.db,data,T+6*H)
        self.assertEqual(g.status(self.db,T+6*H)['gaps'][0]['missing'],5)
        self.assertEqual(lab.item_history(self.path,1,24)['coverage'],23)
        self.assertEqual(lab.replay(self.path,24,20,T+6*H)['count'],2)
        self.assertEqual(len(h.points(self.db,1,T,24,T)),24)

    def test_ingest_and_idempotent_merge(self):
        g.ingest(self.db,snapshot(sold=100),T)
        for _ in range(2):
            h.store(self.db,1,detail(),T+1,720)
        self.assertEqual(len(h.points(self.db,1,T,168,T)),24)
        points=h.points(self.db,1,T,168,T+1)
        self.assertEqual(len(points),48)
        self.assertEqual(points[-1],(T,1000,100,70,'snapshot'))
        self.assertEqual(lab.item_history(self.path,1,168)['inferred'],30*48)
        self.assertEqual(len(h.daily_closes(self.db,1,T,T+1)),2)
        self.assertEqual(self.db.execute("SELECT count(*) FROM candles").fetchone()[0],3)

    def test_reject_partial_future_or_wrong_market(self):
        for mutate in [lambda d:d['house'].update(key='eu-2-116'),
                       lambda d:d['item'].update(id=7),
                       lambda d:d['series']['t'].pop(),
                       lambda d:d['series']['t'].__setitem__(-1,T+1),
                       lambda d:d['series']['sure'].__setitem__(-1,200),
                       lambda d:d['daily']['rows'].append(d['daily']['rows'][0])]:
            data=detail()
            mutate(data)
            with self.assertRaises(ValueError):
                h.store(self.db,1,data,T,720)
        self.assertFalse(self.db.execute('SELECT * FROM hourly_detail').fetchall())

    def test_incremental_budget_and_restart(self):
        g.ingest(self.db,snapshot(),T)
        h.queue(self.db,T,range(1,40))
        self.assertEqual(h.backfill(self.db,T,lambda item,n:detail(),lambda:T+1),'ok')
        with closing(g.open_db(self.path)) as second:
            self.assertIsNone(h.reserve(second,T+59999))
            for i in range(1,12):
                self.assertEqual(h.reserve(second,T+i*60000)[1],i+1)
            self.assertIsNone(h.reserve(second,T+12*60000))
        for i in [1,6]:
            g.ingest(self.db,snapshot(i),T+i*H)
            h.queue(self.db,T+i*H,[1])
        self.assertIsNone(h.reserve(self.db,T+H))
        self.assertEqual(h.reserve(self.db,T+6*H),(T+6*H,1,6))

    def test_throttle_persists(self):
        g.ingest(self.db,snapshot(),T)
        h.queue(self.db,T,[1,2])
        def fail(*args):
            raise HTTPError('api',429,'wait',{'Retry-After':'7200'},None)
        self.assertEqual(h.backfill(self.db,T,fail,lambda:T),'HTTPError')
        self.assertIsNone(h.reserve(self.db,T+H))
        self.assertFalse(self.db.execute("SELECT * FROM detail_fetch").fetchall())
        self.assertEqual(self.db.execute('SELECT resume FROM history_control').fetchone()[0],T+2*H)

    def test_late_backfill_cannot_change_past(self):
        for i in range(3):
            g.ingest(self.db,snapshot(i),T+i*H)
        before=lab.replay(self.path,24,20,T+2*H)
        h.store(self.db,1,detail(300),T+4*H,720)
        after=lab.replay(self.path,24,20,T+5*H)
        self.assertEqual(before,after)
        self.assertEqual(self.db.execute('SELECT count(*) FROM paper_positions').fetchone()[0],0)

    def test_online_replay_and_journal(self):
        g.ingest(self.db,snapshot(),T)
        d=detail(72)
        d['series']['ask'][-20:]=[1000]*20
        h.store(self.db,1,d,T+1,720)
        with self.assertRaises(ValueError):
            lab.replay(self.path,72,20,T,1)
        r=lab.replay(self.path,72,20,T+1,1)
        self.assertEqual(r['count'],72)
        self.assertGreater(r['accounts']['week-conservative']['bought'],0)
        self.assertEqual(r,lab.replay(self.path,72,20,T+2,1))
        with closing(sqlite3.connect(str(self.path)+'.replays.sqlite3')) as journal:
            saved=journal.execute('SELECT payload FROM runs').fetchall()
            self.assertEqual(len(saved),1)
            self.assertEqual(len(h.unpack(saved[0][0])['trace']),72*len(tr.TRIAL))

    def test_deposits_charged_once(self):
        for i in (0,24,25):
            g.ingest(self.db,snapshot(i),T+i*H)
        a=lab.replay(self.path,72,20,T+25*H)['accounts']['week-conservative']
        b=lab.replay(self.path,72,20,T+25*H,0,3)['accounts']['week-conservative']
        self.assertEqual(a['cash']-b['cash'],300)
        self.assertEqual(a['realized']-b['realized'],300)

    def test_calendar_has_knowledge_cutoff(self):
        cal=self.path.with_suffix('.json')
        def ts(t):
            return datetime.fromtimestamp(t/1000,timezone.utc).isoformat()
        cal.write_text(json.dumps([dict(kind='raid',start=ts(T-4*h.DAY),end=ts(T+H))]))
        h.calendar_update(self.db,cal,T)
        points=[(T-i*h.DAY,100) for i in range(1,4)]
        self.assertNotIn('raid',h.context(self.db,points,T,T-1))
        self.assertEqual(h.context(self.db,points,T,T)['raid']['median'],100)

    def test_additive_migration(self):
        g.ingest(self.db,snapshot(),T)
        tr.cycle(self.db,g.MARKET,T,g.STALE_AFTER)
        rows=self.db.execute('SELECT * FROM paper_positions').fetchall()
        self.db.executescript('DROP TABLE overview_data; DROP TABLE hourly_seed; DROP TABLE decisions;')
        with closing(g.open_db(self.path)) as db:
            self.assertEqual(g.ingest(db,snapshot(),T+1),'duplicate')
            self.assertEqual(rows,db.execute('SELECT * FROM paper_positions').fetchall())
            self.assertFalse(db.execute('PRAGMA foreign_key_check').fetchall())
            self.assertEqual(db.execute('PRAGMA integrity_check').fetchone()[0],'ok')

    def test_partial_and_price_evidence(self):
        for i,p in [(0,1000),(1,1500),(2,1500)]:
            g.ingest(self.db,snapshot(i,p,100),T+i*H)
            if i:
                d=detail(1,T+i*H)
                d['series']['ask']=[1500]
                d['series']['hi']=[1300 if i==1 else 1500]
                h.store(self.db,1,d,T+i*H,1)
            tr.cycle(self.db,g.MARKET,T+i*H,g.STALE_AFTER)
        sold=self.db.execute("SELECT quantity-remaining FROM paper_positions WHERE scenario='week-conservative'").fetchone()[0]
        self.assertEqual(sold,8)

    def test_failure_retains_history_and_rolls_back(self):
        g.ingest(self.db,snapshot(),T)
        h.store(self.db,1,detail(),T,720)
        d=detail()
        d['series']['sold'][0]=7000
        with self.assertRaises(ValueError):
            h.store(self.db,1,d,T+1,720)
        self.assertEqual(self.db.execute("SELECT max(sold) FROM hourly_detail").fetchone()[0],100)
        self.db.execute("""CREATE TRIGGER stop BEFORE INSERT ON decisions
                        BEGIN SELECT RAISE(ABORT,'fail'); END""")
        with self.assertRaises(sqlite3.IntegrityError):
            tr.cycle(self.db,g.MARKET,T,g.STALE_AFTER)
        self.assertFalse(self.db.execute("SELECT 1 FROM paper_positions").fetchone())

    def test_partial_day_never_enters_prior_close(self):
        d=detail()
        h.store(self.db,1,d,T,720)
        d['daily']['rows'][-1][4]=700
        h.store(self.db,1,d,T+H,720)
        self.assertEqual(set(h.daily_closes(self.db,1,T,T+H).values()),{130})
        self.assertIn(700,h.daily_closes(self.db,1,T+h.DAY,T+H).values())
