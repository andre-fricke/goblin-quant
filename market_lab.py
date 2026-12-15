"""Item analytics and isolated point-in-time strategy replay."""
from collections import defaultdict
from contextlib import closing
from datetime import datetime
from statistics import median_low
import sqlite3

import goblinquant as g
import trading as tr

WINDOWS = (24, 72, 168, 720)


def source(path):
    return path.resolve().as_uri() + "?mode=ro"


def catalog(path):
    with closing(sqlite3.connect(source(path), uri=True)) as db:
        return db.execute("SELECT id,name FROM items ORDER BY name,id").fetchall()


def timing(points):
    # Average repeated wall-clock hours within a day only once (DST).
    groups = defaultdict(lambda: defaultdict(list))
    for stamp, price, sold in points:
        if price:
            local = datetime.fromtimestamp(stamp/1000)
            groups[local.hour][local.date()].append((price,sold))
    result = []
    for hour, days in groups.items():
        asks = [median_low([p for p,v in row]) for row in days.values()]
        active = [median_low([p for p,v in row if v]) for row in days.values()
                  if any(v for p,v in row)]
        result.append(dict(hour=hour, days=len(asks), active=len(active),
                           buy=median_low(asks) if len(asks)>=3 else None,
                           sell=median_low(active) if len(active)>=3 else None))
    return sorted(result, key=lambda x:x["hour"])


def item_history(path, item, hours):
    if hours not in WINDOWS or not 0 < item < 2**63:
        raise ValueError("Invalid history request")
    with closing(sqlite3.connect(source(path), uri=True)) as db:
        points = db.execute("""
            SELECT h.source_ms,q.ask_copper,s.sold_hour FROM snapshots h
            LEFT JOIN quotes q ON q.snapshot_id=h.id AND q.item_id=?
            LEFT JOIN signals s ON s.snapshot_id=h.id AND s.item_id=q.item_id
            WHERE h.market=? AND h.source_ms>(
                SELECT max(source_ms)-? FROM snapshots WHERE market=?)
            ORDER BY h.source_ms
        """, (item,g.MARKET,hours*g.HOUR,g.MARKET)).fetchall()
    prices = sorted(p for t,p,v in points if p)
    spread = None
    if len(prices)>=6:
        spread = round(100*(prices[3*len(prices)//4]-prices[len(prices)//4])/median_low(prices),1)
    return dict(points=points, timing=timing(points), spread=spread,
                median=median_low(prices) if prices else None)


def replay(path, hours, roi, now):
    if hours not in WINDOWS or not 0 <= roi <= 100:
        raise ValueError("Invalid replay settings")
    rules = tr.Rules(min_roi=roi)
    with closing(sqlite3.connect(":memory:", uri=True)) as db:
        tr.setup(db)
        db.execute("ATTACH DATABASE ? AS archive", (source(path),))
        # Only the snapshot IDs already observed are visible to the trading engine.
        # Each step ends its read transaction so imports can continue during a replay.
        db.executescript("""
            CREATE TABLE snapshots(id INTEGER PRIMARY KEY, market TEXT, source_ms INTEGER,
                                   UNIQUE(market,source_ms));
            CREATE TEMP VIEW quotes AS SELECT * FROM archive.quotes;
            CREATE TEMP VIEW signals AS SELECT * FROM archive.signals;
            CREATE TEMP VIEW items AS SELECT * FROM archive.items;
        """)
        rows = db.execute("""
            SELECT id,source_ms,imported_ms FROM archive.snapshots
            WHERE market=? AND source_ms<=? AND imported_ms<=? ORDER BY imported_ms,id
        """, (g.MARKET,now,now)).fetchall()
        if not rows:
            raise ValueError("No market history yet.")
        cutoff = max(t for key,t,seen in rows)-hours*g.HOUR
        valid = []
        for key,t,seen in rows:
            if valid and t <= valid[-1][1]:
                continue  # Late backfills must not change earlier decisions.
            if 0 <= seen-t < g.STALE_AFTER and t>cutoff-720*g.HOUR:
                valid.append((key,t))
        stamps = [t for key,t in valid if t>cutoff]
        if len(stamps)<2:
            raise ValueError("At least two fresh historical snapshots are needed.")
        accounts = {}
        curve = []
        for key,t in valid:
            with db:
                db.execute("INSERT INTO snapshots VALUES(?,?,?)",(key,g.MARKET,t))
                if t<=cutoff:
                    continue
                for scenario in tr.TRIAL:
                    p = tr._step(db,g.MARKET,t,g.STALE_AFTER,True,scenario,rules)
                    mark = tr.valuation(db,g.MARKET,scenario,t,p["cash"])
                    curve.append(dict(stamp=t,scenario=scenario,equity=mark["equity"]))
                    if t == stamps[-1]:
                        lots = mark.pop("lots")
                        slow = sum(d["remaining"]>0 and t-d["opened"]>=24*g.HOUR for d in lots)
                        accounts[scenario] = dict(mark,realized=p["realized"],tied=p["tied"],
                                                   slow=slow,lots=len(lots),cash=p["cash"])
        gaps = sum(max(0,(b-a+g.HOUR//2)//g.HOUR-1) for a,b in zip(stamps,stamps[1:]))
        return dict(accounts=accounts,curve=curve[::-1],start=stamps[0],end=stamps[-1],
                    count=len(stamps),missing=gaps,roi=roi,
                    excluded=sum(t>cutoff for k,t,seen in rows)-len(stamps))
