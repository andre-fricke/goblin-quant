"""Exhaustive Berlin visit comparisons on a fixed, read-only market window."""
from collections import Counter
from contextlib import closing
from itertools import combinations
import logging
import sqlite3
import time
import zlib

import archive_sweep
import goblinquant as g
import history
import market_lab
import trading as tr

PLANS = tuple(hours for n in (1,2,3) for hours in combinations(range(24),n))
FIELDS = ("capped","realized","lost","tied","lots","reposts")


class Window:
    """Share only market evidence across plans. Clear scratch trades between plans."""
    def __init__(self,db,path,now,*,since=None):
        self.db = db
        _,valid,cutoff,stamps = market_lab.prepare_replay(db,path,168,now,since=since)
        self.rows = [row for row in valid if row[1]>cutoff]
        self.imports = {t:seen for _,t,seen in self.rows}
        self.start,self.end = stamps[0],stamps[-1]
        self.cache = {}
        self.rules = tr.Rules()
        db.executemany("INSERT INTO snapshots VALUES(?,?,?)",
                       ((key,g.MARKET,t) for key,t,_ in valid if t<=cutoff))
        db.commit()

    def compare(self,hours,*,ledger=None,exclude=(),half_flow=False):
        strategies = ("week-conservative",) if exclude or half_flow else tr.TRIAL
        visits,plan = market_lab.session_plan(self.rows,hours)
        db = self.db
        reposts = Counter()
        try:
            for key,stamp,_ in self.rows:
                db.execute("INSERT INTO snapshots VALUES(?,?,?)",(key,g.MARKET,stamp))
                if key not in visits and stamp!=self.end:
                    continue
                # No player action between visits. Settle each outstanding listing
                # up to its own expiry using the knowledge cutoff of each observation.
                for name in strategies:
                    tr.settle(db,g.MARKET,name,stamp,self.rules,paper=True,imports=self.imports,
                              fill_divisor=20 if half_flow else 10,
                              ledger=ledger if name=="week-conservative" else None)
                for tick in visits.get(key,()):
                    cache = self.cache.setdefault((key,tick),{})
                    vendors = cache.get("vendors")
                    if vendors is None:
                        vendors = tr.vendor_prices(db,key)
                    if exclude:
                        # Filter before allocation, leaving the shared evidence intact.
                        rows = cache["rows"] if "rows" in cache else tr.screen_rows(db,key)
                        cache = dict(cache,rows=[r for r in rows if r[0] not in exclude],
                                     limits=cache.get("limits",{}))
                    for name in strategies:
                        reasons = {} if ledger is not None else None
                        result = tr._step(db,g.MARKET,tick,g.STALE_AFTER,True,name,self.rules,
                                          known=tick,vendors=vendors,phase="visit",cache=cache,reasons=reasons)
                        if ledger is not None:
                            ledger.visit(tick,name,result,reasons)
                        reposts[name] += sum(e["kind"]=="post" for e in result["listings"])
                    if "vendors" not in cache:
                        cache["vendors"] = {r[0]:vendors[r[0]] for r in cache["rows"]}
                    # Release the attached archive read lock between visits.
                    db.commit()
            plan["accounts"] = {}
            for name in strategies:
                events = []
                tr.update_listings(db,g.MARKET,name,self.end,self.rules,{},events,online=False)
                if ledger is not None and name=="week-conservative":
                    ledger.expiries(events)
                a = tr.portfolio(db,g.MARKET,name,self.end,self.rules)
                mark = tr.valuation(db,g.MARKET,name,self.end,a["cash"])
                if ledger is not None:
                    ledger.finish(name,mark["lots"])
                plan["accounts"][name] = dict(capped=mark["capped"],realized=a["realized"],
                    lost=a["lost"],tied=a["tied"],lots=len(mark["lots"]),reposts=reposts[name])
            return plan
        finally:
            db.rollback()
            with db:
                for table in ("paper_deposits","paper_positions","paper_fills","decisions"):
                    db.execute("DELETE FROM main."+table)
                db.execute("DELETE FROM main.snapshots WHERE source_ms>=?",(self.start,))


def rank(plans):
    """Report completed tiers only. Separate fixed-pair extensions from new optima."""
    by_name = {}
    for name in tr.TRIAL:
        winners = []
        for n in (1,2,3):
            eligible = [dict(hours=list(p["hours"]),visits=p["visits"],missed=p["missed"],**p["accounts"][name])
                        for p in plans if len(p["hours"])==n and p["visits"]
                        and p["accounts"][name]["capped"] is not None]
            eligible.sort(key=lambda a:(-a["capped"],-a["realized"],a["missed"],a["hours"]))
            best = eligible[0].copy() if eligible else None
            if best:
                best["ties"] = sum(a["capped"]==best["capped"] for a in eligible)
                best["eligible"] = len(eligible)
                if winners and winners[-1]:
                    prev = winners[-1]
                    extension = next((a for a in eligible if set(prev["hours"])<set(a["hours"])
                                      and a["visits"]>prev["visits"]),None)
                    if extension:
                        best["extension"] = dict(extension,delta=extension["capped"]-prev["capped"],
                                                 extra=extension["visits"]-prev["visits"])
            winners.append(best)
        by_name[name] = winners
    return by_name


def latest(path,now):
    file = archive_sweep.path_for(path)
    if not file.exists():
        return None
    try:
        with closing(sqlite3.connect(market_lab.source(file),uri=True,timeout=.25)) as db:
            if not db.execute("SELECT 1 FROM sqlite_master WHERE name='visit_search'").fetchone():
                return None
            row = db.execute("SELECT summary FROM visit_search WHERE end_ms<=? ORDER BY end_ms DESC LIMIT 1",
                             (now,)).fetchone()
            return history.unpack(row[0]) if row else None
    except (sqlite3.Error,OSError,ValueError,zlib.error):
        logging.exception("Cannot read visit search")
        return None


def search(path,now,baseline,stop=lambda:False):
    if (not baseline or baseline["day"]!=now//history.DAY or not baseline.get("schedules")
            or not baseline["end"] <= baseline.get("asOf",0) <= now):
        return
    end = baseline["end"]
    prior = latest(path,end)
    if prior and prior["end"]==end and prior["done"]==len(PLANS):
        return
    with closing(sqlite3.connect(archive_sweep.path_for(path))) as journal, \
            closing(sqlite3.connect(":memory:",uri=True)) as db:
        journal.executescript("""
            CREATE TABLE IF NOT EXISTS visit_search(end_ms INTEGER PRIMARY KEY,summary BLOB);
            CREATE TABLE IF NOT EXISTS visit_runs(end_ms INTEGER,idx INTEGER,result BLOB,
                PRIMARY KEY(end_ms,idx)) WITHOUT ROWID;
        """)
        with journal:
            journal.execute("DELETE FROM visit_runs WHERE end_ms<?",(end,))
        window = Window(db,path,baseline["asOf"])
        if (window.start,window.end,len(window.rows))!=(baseline["start"],end,baseline["count"]):
            raise ValueError("Visit search window mismatch")
        plans = [history.unpack(blob) for blob, in journal.execute(
            "SELECT result FROM visit_runs WHERE end_ms=? ORDER BY idx",(end,))]
        if not plans:
            for reference in baseline["schedules"]:
                if stop():
                    return
                if window.compare(reference["hours"]) != reference:
                    raise ValueError("Visit search disagrees with detailed replay")
        checkpoint = len(plans)
        leaders = prior["leaders"] if prior and prior["end"]==end else {}
        for idx in range(checkpoint,len(PLANS)):
            if stop():
                return
            plans.append(window.compare(PLANS[idx]))
            done = len(plans)
            tier = done in (24,300,len(PLANS))
            if tier or done-checkpoint>=24:
                if tier:
                    leaders = rank(plans)
                summary = dict(start=window.start,end=end,done=done,total=len(PLANS),
                               count=len(window.rows),missing=baseline["missing"],
                               leaders=leaders)
                with journal:
                    journal.executemany("INSERT INTO visit_runs VALUES(?,?,?)",
                        ((end,j,history.pack(plans[j])) for j in range(checkpoint,done)))
                    journal.execute("INSERT OR REPLACE INTO visit_search VALUES(?,?)",(end,history.pack(summary)))
                checkpoint = done
                time.sleep(.025)


def report(search):
    if not search:
        return []
    def hours(row):
        return "+".join(f"{h:02d}:00" for h in row["hours"])
    lines = [f"Visit search Berlin | {g.utc(search['start'])} to {g.utc(search['end'])}"
             f" | {search['done']}/{search['total']} schedules | {search['count']} snapshots"
             f" | {search['missing']} gaps | best historical capped equity from 100g, in sample"]
    for name,winners in search["leaders"].items():
        for n,b in enumerate(winners,1):
            if not b:
                continue
            lines.append(f"Best {name} {n}x | {hours(b)} | capped {tr.money(b['capped'])}"
                         f" | realized {tr.money(b['realized'])} | lost {tr.money(b['lost'])}"
                         f" | tied {tr.money(b['tied'])} | {b['lots']} buys | {b['reposts']} reposts"
                         f" | {b['visits']} visits | {b['missed']} missed | {b['ties']} tied of {b['eligible']}")
            ext = b.get("extension")
            if ext:
                lines.append(f"Extra visit {name} {n}x | {hours(ext)} | delta {tr.money(ext['delta'])}"
                             f" | {ext['extra']} additional visits | {ext['missed']} missed")
    return lines
