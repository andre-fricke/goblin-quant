"""Fixed, non-overlapping V2/V3 trials. Never write into a trading portfolio."""
from collections import Counter, defaultdict
from contextlib import closing
import logging
import sqlite3
import zlib

import archive_sweep
import goblinquant as g
import history
import market_lab
import risk
import trading as tr

PAIR = (tr.V2,tr.V3)
WEEK = 168
H = g.HOUR


def measures(lots, fills, end):
    exits = {str(h):[0,0] for h in (24,48,72)}
    residual = due = missed = unknown = pending = 0
    errors = []
    for key,(capital,eta) in lots.items():
        age = end-key[1]
        sold = 0
        closed = None
        remaining = capital
        for stamp,value in fills.get(key,()):
            elapsed = stamp-key[1]
            sold += value
            if elapsed <= 72*H:
                remaining -= value
            if sold >= capital:
                closed = elapsed
                break
        for h,(hits,total) in exits.items():
            if age>=int(h)*H:
                exits[h]=[hits+int(closed is not None and closed<=int(h)*H),total+1]
        if age>=72*H:
            residual+=remaining
        elif closed is None:
            pending+=1
        if not eta:
            unknown+=1
        elif age>=eta*H:
            due+=1
            missed+=int(closed is None or closed>eta*H)
            if closed is not None:
                errors.append(abs(closed-eta*H))
    return dict(exits=exits,residual=residual,due=due,missed=missed,unknown=unknown,
                late=len(lots)-exits["72"][1],openLate=pending,matched=len(errors),
                errorHours=round(sum(errors)/len(errors)/H,2) if errors else None)


def replay(path,start,hours,stop,exclude=None):
    until=start+hours*H
    rules=tr.Rules()
    groups=Counter()
    lots={s:{} for s in PAIR}
    peaks=dict.fromkeys(PAIR,rules.capital)
    drops=dict.fromkeys(PAIR,0)
    accounts={}
    slots=set()
    with closing(sqlite3.connect(":memory:",uri=True)) as db:
        _,rows,_,_=market_lab.prepare_replay(db,path,WEEK,until-1,since=start-1,min_count=0)
        # Reconstruct the item names used by group limits at each import.
        db.executescript("""
            DROP VIEW temp.items;
            CREATE TEMP TABLE items(id INTEGER PRIMARY KEY,name TEXT);
            INSERT INTO items SELECT * FROM archive.items;
            UPDATE items SET name=(SELECT original FROM archive.name_changes
                WHERE item=items.id ORDER BY learned LIMIT 1)
                WHERE id IN (SELECT item FROM archive.name_changes);
        """)
        last_seen=-1
        for key,t,seen in rows:
            if stop():
                return None
            with db:
                db.execute("INSERT INTO snapshots VALUES(?,?,?)",(key,g.MARKET,t))
                if t<start:
                    continue
                db.execute("""INSERT OR REPLACE INTO temp.items SELECT item,name FROM archive.name_changes
                    WHERE learned>? AND learned<=? ORDER BY learned""",(last_seen,seen))
                last_seen=seen
                slots.add(t//H)
                vendors=tr.vendor_prices(db,key)
                cache={}
                if exclude:
                    cache=dict(rows=[r for r in tr.screen_rows(db,key) if r[0] in vendors
                        and risk.group(r[1])!=exclude and isinstance(tr.candidate(r,rules,rules.item_limit),dict)],limits={})
                # Adaptive supplies calibration only from its own prior fills in this week.
                for s in ("adaptive",*PAIR):
                    p=tr._step(db,g.MARKET,t,g.STALE_AFTER,True,s,rules,known=seen,vendors=vendors,cache=cache)
                    if s not in PAIR:
                        continue
                    for d in p["deals"]:
                        lots[s][d["item"],t]=(d["cost"],d.get("etaHours"))
                        groups[risk.group(d["name"])]+=d["cost"]
                    equity=tr.valuation(db,g.MARKET,s,t,p["cash"])["capped"]
                    if equity is None:
                        drops[s]=None
                    elif drops[s] is not None:
                        peaks[s]=max(peaks[s],equity)
                        drops[s]=max(drops[s],peaks[s]-equity)
                    accounts[s]=dict(capped=equity,drawdown=drops[s],lost=p["lost"],locked=p["locked"],
                                     realized=p["realized"],buys=len(lots[s]))
        for s,a in accounts.items():
            fills=defaultdict(list)
            for item,opened,t,value in db.execute("""SELECT item,opened,stamp,capital FROM paper_fills
                    WHERE scenario=? ORDER BY stamp""",(s,)):
                fills[item,opened].append((t,value))
            # A missing final quote must not turn into a stale closing valuation.
            if (until-1)//H not in slots:
                a["capped"]=None
            a.update(measures(lots[s],fills,until-1))
    return dict(start=start,hours=hours,missing=hours-len(slots),accounts=accounts,
                largest=min(groups,key=lambda k:(-groups[k],k)) if groups else None)


def verdict(weeks):
    if len(weeks)!=2 or any(w["hours"]!=WEEK or w["missing"]*10>WEEK or
                            any(s not in w["accounts"] for s in PAIR) for w in weeks):
        return "Provisional"
    def results(s):
        return [w["accounts"][s] for w in weeks]
    a,b=map(results,PAIR)
    for side in (a,b):
        if (sum(x["exits"]["72"][1] for x in side)<30 or
                any(x["drawdown"] is None or x["capped"] is None for x in side)):
            return "Provisional"
    if (all(y["capped"]>x["capped"] for x,y in zip(a,b))
            and sum(y["realized"] for y in b)>=sum(x["realized"] for x in a)
            and max(y["drawdown"] for y in b)<=max(x["drawdown"] for x in a)
            and sum(y["residual"] for y in b)<=sum(x["residual"] for x in a)):
        return "V3 meets paper criteria"
    return "Keep observing both"


def latest(path,now):
    file=archive_sweep.path_for(path)
    if not file.exists():
        return None
    try:
        with closing(sqlite3.connect(market_lab.source(file),uri=True,timeout=.25)) as db:
            if db.execute("SELECT 1 FROM sqlite_master WHERE name='validation'").fetchone():
                row=db.execute("SELECT data FROM validation WHERE id=1 AND through<=?",(now,)).fetchone()
                return history.unpack(row[0]) if row else None
    except (sqlite3.Error,OSError,zlib.error,ValueError):
        logging.exception("Cannot read strategy validation")
    return None


def update(path,now,stop=lambda:False):
    with closing(sqlite3.connect(market_lab.source(path),uri=True)) as db:
        first,last=db.execute("""SELECT min(CASE WHEN a.stamp IS NOT NULL AND b.stamp IS NOT NULL
            THEN h.source_ms END),max(h.source_ms) FROM snapshots h
            LEFT JOIN paper_cycles a ON a.market=h.market AND a.stamp=h.source_ms AND a.scenario=?
            LEFT JOIN paper_cycles b ON b.market=h.market AND b.stamp=h.source_ms AND b.scenario=?
            WHERE h.market=? AND h.imported_ms<=? AND h.imported_ms-h.source_ms BETWEEN 0 AND ?""",
            (*PAIR,g.MARKET,now,g.STALE_AFTER-1)).fetchone()
    if first is None or stop():
        return
    anchor=first//H*H
    hours=min(2*WEEK,((last-anchor)//H//24)*24)
    old=latest(path,now)
    previous=old["weeks"] if old and old["start"]==anchor else []
    if old and old["start"]==anchor and old["hours"]>=hours:
        return
    weeks=[]
    for i in range(2):
        length=min(WEEK,hours-i*WEEK)
        if length<=0:
            break
        if i<len(previous) and previous[i]["hours"]==length:
            weeks.append(previous[i])
            continue
        w=replay(path,anchor+i*WEEK*H,length,stop)
        if w is None or stop():
            return
        if w["largest"]:
            alt=replay(path,w["start"],length,stop,w["largest"])
            if alt is None or stop():
                return
            for s,a in w["accounts"].items():
                a["without"]=alt["accounts"][s]["capped"]
        weeks.append(w)
    data=dict(start=anchor,hours=hours,weeks=weeks,verdict=verdict(weeks))
    with closing(sqlite3.connect(archive_sweep.path_for(path))) as db,db:
        db.execute("CREATE TABLE IF NOT EXISTS validation(id INTEGER PRIMARY KEY,through INTEGER,data BLOB)")
        db.execute("INSERT OR REPLACE INTO validation VALUES(1,?,?)",(anchor+hours*H,history.pack(data)))


def report(d):
    if not d:
        return []
    lines=[f"Independent V2 / V3 | {d['hours']}/336h | {d['verdict']} | 100g each week | copper"]
    for w in d["weeks"]:
        lines.append(f"Week from {g.utc(w['start'])} | {w['hours']}h | missing {w['missing']} | excluded group in separate run: {w['largest']}")
        for s,a in w["accounts"].items():
            lines.append(s+" | "+" | ".join(f"{k} {v if v is not None else 'unknown'}" for k,v in a.items()))
    return lines
