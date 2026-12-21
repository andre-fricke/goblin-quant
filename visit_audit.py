"""One reproducible study of the first completed Conservative schedule search."""
from collections import Counter, defaultdict
from contextlib import closing
from datetime import datetime, timedelta
import logging
import sqlite3
from zoneinfo import ZoneInfo
import zlib

import archive_sweep
import goblinquant as g
import history
import market_lab
import trading as tr
import visit_search

BASE = "week-conservative"
PEERS = ("adaptive",tr.V2,tr.V3)
ZONE = ZoneInfo("Europe/Berlin")


def day(stamp):
    return datetime.fromtimestamp(stamp/1000,ZONE).date()


class Ledger:
    def __init__(self,start,end):
        self.days = {str(day(start)+timedelta(days=i)):dict(buys=0,sold=0,lost=0,realized=0)
                     for i in range((day(end)-day(start)).days+1)}
        self.fills = defaultdict(list)
        self.decisions = {}
        self.lots = []
        self.evidence = 0

    def sale(self,stamp,opened,item,units,margin,detail):
        d = self.days[str(day(stamp))]
        d["sold"] += units
        d["realized"] += margin
        self.fills[opened,item].append((stamp,units))
        if detail and detail[0] is not None:
            self.evidence += units

    def expiries(self,events):
        for event in events:
            if event["kind"]=="expiry":
                d = self.days[str(day(event["stamp"]))]
                d["lost"] += event["loss"]
                d["realized"] -= event["loss"]

    def visit(self,tick,name,result,reasons):
        if name==BASE:
            self.expiries(result["listings"])
            self.days[str(day(tick))]["buys"] += len(result["deals"])
        if name in PEERS or name==BASE:
            self.decisions[tick,name] = ({d["item"]:d["quantity"] for d in result["deals"]},reasons)

    def finish(self,name,lots):
        if name==BASE:
            self.lots = lots

    def summarize(self,plan,end):
        base = plan["accounts"][BASE]
        items = {}
        matching = {name:Counter() for name in PEERS}
        contributions = {name:Counter() for name in PEERS}
        for lot in self.lots:
            item,tick = lot["item"],lot["opened"]
            b = items.setdefault(item,dict(item=item,name=lot["name"],bought=0,sold=0,
                                           realized=0,capped=0,lost=0,tied=0,orders=[]))
            b["bought"] += lot["quantity"]
            b["sold"] += lot["quantity"]-lot["remaining"]
            b["tied"] += lot["cost"]
            b["lost"] += lot["lost"]
            b["realized"] += lot["realized"]
            contribution = lot["realized"]+lot["remaining"]*(lot["cappedNet"] or 0)-lot["cost"]
            b["capped"] += contribution
            order = dict(tick=tick,qty=lot["quantity"],price=lot["price"],target=lot["target"],capped=contribution,peers={})
            for name in PEERS:
                bought,reasons = self.decisions[tick,name]
                qty = bought.get(item)
                reason = "same size" if qty==lot["quantity"] else "different size" if qty else reasons[item]
                matching[name][reason] += 1
                contributions[name][reason] += contribution
                order["peers"][name] = qty or reason
            b["orders"].append(order)
        ranked = sorted(items.values(),key=lambda d:(-d["capped"],d["item"]))
        if (sum(d["realized"] for d in self.days.values())!=base["realized"]
                or sum(b["capped"] for b in ranked)!=base["capped"]-tr.Rules().capital
                or sum(b["lost"] for b in ranked)!=base["lost"]):
            raise ValueError("Visit ledger does not reconcile")
        horizons = []
        for h in (24,48,72):
            eligible = [lot for lot in self.lots if lot["opened"]+h*g.HOUR<=end]
            closed = 0
            for lot in eligible:
                fills = self.fills[lot["opened"],lot["item"]]
                closed += sum(q for t,q in fills if t<=lot["opened"]+h*g.HOUR)==lot["quantity"]
            horizons.append(dict(hours=h,closed=closed,total=len(eligible)))
        for name in PEERS:
            matching[name]["peer only"] = sum(len(buys.keys()-self.decisions[tick,BASE][0].keys())
                for (tick,key),(buys,_) in self.decisions.items() if key==name)
        return dict(hours=plan["hours"],visits=plan["visits"],missed=plan["missed"],items=ranked,
                    days=self.days,exits=horizons,matching=matching,contributions=contributions,splitUnits=self.evidence,
                    sold=sum(d["sold"] for d in self.days.values()),
                    accounts={name:plan["accounts"][name] for name in (BASE,*PEERS)})


def analyze(window,winner):
    hours = winner["hours"]
    ledger = Ledger(window.start,window.end)
    plan = window.compare(hours,ledger=ledger)
    if (any(plan["accounts"][BASE][k]!=winner[k] for k in visit_search.FIELDS)
            or any(plan[k]!=winner[k] for k in ("visits","missed"))):
        raise ValueError("Cannot reproduce selected Conservative schedule")
    result = ledger.summarize(plan,window.end)
    excluded = [b["item"] for b in result["items"][:3] if b["capped"]>0]
    result["excluded"] = excluded
    result["without"] = (window.compare(hours,exclude=excluded) if excluded else plan)["accounts"][BASE]
    result["stress"] = window.compare(hours,half_flow=True)["accounts"][BASE]
    return result


def latest(path,now):
    file = archive_sweep.path_for(path)
    if not file.exists():
        return None
    try:
        with closing(sqlite3.connect(market_lab.source(file),uri=True,timeout=.25)) as db:
            if not db.execute("SELECT 1 FROM sqlite_master WHERE name='visit_audit'").fetchone():
                return None
            row = db.execute("SELECT data FROM visit_audit WHERE id=1 AND source_end<=?",(now,)).fetchone()
            return history.unpack(row[0]) if row else None
    except (sqlite3.Error,OSError,ValueError,zlib.error):
        logging.exception("Cannot read visit diagnostics")
        return None


def store(path,study):
    with closing(sqlite3.connect(archive_sweep.path_for(path))) as journal,journal:
        journal.execute("CREATE TABLE IF NOT EXISTS visit_audit(id INTEGER PRIMARY KEY,source_end INTEGER,data BLOB)")
        journal.execute("INSERT OR REPLACE INTO visit_audit VALUES(1,?,?)",(study["end"],history.pack(study)))


def update(path,now,stop=lambda:False):
    """Keep the original selection fixed even when a new daily ranking replaces it."""
    if stop():
        return
    study = latest(path,now)
    if not study:
        search = visit_search.latest(path,now)
        if not search or search["done"]!=search["total"]:
            return
        base = archive_sweep.portfolio_result(path,search["end"])
        if not base or base["end"]!=search["end"] or not base.get("asOf"):
            return
        winners = [b for b in search["leaders"][BASE] if b]
        if not winners:
            return
        study = dict(start=search["start"],end=search["end"],frozen=now,plans=[],forward=None)
        with closing(sqlite3.connect(":memory:",uri=True)) as db:
            window = visit_search.Window(db,path,base["asOf"])
            if (window.start,window.end,len(window.rows))!=(study["start"],study["end"],search["count"]):
                raise ValueError("Archive differs from selected visit window")
            for winner in winners:
                if stop():
                    return
                study["plans"].append(analyze(window,winner))
        store(path,study)
        return
    start = study["frozen"]
    hours = next((h for h in (168,72,48,24) if now>=start+h*g.HOUR),0)
    if hours <= (study["forward"] or {}).get("hours",0):
        return
    until = start+hours*g.HOUR
    forward = dict(hours=hours,until=until,plans=[],count=0)
    with closing(sqlite3.connect(":memory:",uri=True)) as db:
        try:
            window = visit_search.Window(db,path,until,since=start)
        except ValueError as exc:
            if str(exc) not in ("No market history yet.","At least two fresh historical snapshots are needed."):
                raise
        else:
            forward.update(count=len(window.rows),start=window.start,end=window.end)
            schedules = [tuple(p["hours"]) for p in study["plans"]]+[(20,),(9,20)]
            for schedule in dict.fromkeys(schedules):
                if stop():
                    return
                plan = window.compare(schedule)
                forward["plans"].append(dict(hours=list(schedule),visits=plan["visits"],
                    missed=plan["missed"],**plan["accounts"][BASE]))
    study["forward"] = forward
    store(path,study)


def report(study):
    if not study:
        return []
    def times(p):
        return "+".join(f"{h:02d}:00" for h in p["hours"])
    def totals(a):
        capped = "n/a" if a["capped"] is None else tr.money(a["capped"])
        return (f"capped {capped} | realized {tr.money(a['realized'])} | lost {tr.money(a['lost'])}"
                f" | tied {tr.money(a['tied'])} | {a['lots']} buys")
    lines = ["",f"Conservative audit | {g.utc(study['start'])} to {g.utc(study['end'])} | Berlin visits and days",
             "100g per run | in sample | simulated sales only | deposits included in realized"]
    for p in study["plans"]:
        lines.append(f"Audit {times(p)} | {p['visits']} visits | {p['missed']} missed | "+totals(p["accounts"][BASE]))
        lines.append("Reallocated without "+", ".join("#"+str(i) for i in p["excluded"])+" | "+totals(p["without"]))
        lines.append("5% hourly flow | "+totals(p["stress"]))
        lines.append(f"Units with sales split {p['splitUnits']}/{p['sold']} | mature full exits "+
                     " | ".join(f"{w['hours']}h {w['closed']}/{w['total']}" for w in p["exits"]))
        for key in PEERS:
            lines.append(f"Same visits {key} | "+totals(p["accounts"][key])+" | "+
                         ", ".join(f"{k} {v}" for k,v in sorted(p["matching"][key].items())))
            lines.append(f"Conservative capped P&L by {key} decision | "+
                         ", ".join(f"{k} {tr.money(v)}" for k,v in sorted(p["contributions"][key].items())))
        for date,d in sorted(p["days"].items()):
            lines.append(f"Day {date} | {d['buys']} buys | {d['sold']} sold | lost {tr.money(d['lost'])} | realized {tr.money(d['realized'])}")
        lines.append("Item | bought/sold | realized/capped P&L/lost/open cost (copper) | Berlin purchase, qty @ cost > target, capped P&L, Adaptive/V2/V3 qty or reason")
        for b in p["items"]:
            name = " ".join(b["name"].split()).replace("|","/")[:100]
            orders = []
            for o in b["orders"]:
                when = datetime.fromtimestamp(o["tick"]/1000,ZONE).strftime("%m-%d %H")
                peers = "/".join(str(o["peers"][name]) for name in PEERS)
                orders.append(f"{when}h {o['qty']}@{o['price']}>{o['target']} ({o['capped']}) {peers}")
            lines.append(f"{name} #{b['item']} | {b['bought']}/{b['sold']} | "
                         f"{b['realized']}/{b['capped']}/{b['lost']}/{b['tied']} | "+", ".join(orders))
    lines.append(f"Frozen Conservative schedules | {g.utc(study['frozen'])} | fresh 100g | later observations only")
    f = study["forward"]
    if f:
        lines.append(f"Forward {f['hours']}h | {f['count']} snapshots | cutoff {g.utc(f['until'])}")
        for p in f["plans"]:
            lines.append(f"Forward {times(p)} | {p['visits']} visits | {p['missed']} missed | "+totals(p))
    return lines
