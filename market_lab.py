"""Item analytics and isolated point-in-time strategy replay."""
from collections import defaultdict
from contextlib import closing
from datetime import datetime
from statistics import median_low
import sqlite3
import hashlib
import time
from zoneinfo import ZoneInfo
import history

import goblinquant as g
import trading as tr
import risk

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
        end = db.execute("SELECT max(source_ms) FROM snapshots WHERE market=?",(g.MARKET,)).fetchone()[0]
        if not end:
            raise ValueError("No market snapshot yet.")
        db.execute("BEGIN")
        observations = history.points(db,item,end,hours,2**63-1)
        closes = history.daily_closes(db,item,end,2**63-1)
        detail = db.execute("SELECT max(stamp) FROM detail_fetch WHERE item=?",(item,)).fetchone()[0]
        points = [row[:3] for row in observations]
        highs = {t:hi for t,hi in db.execute("""SELECT t,hi FROM hourly_detail
            WHERE item=? AND t BETWEEN ? AND ?""", (item,end-hours*g.HOUR,end))}
        evidence_by_hour = [(sure, highs.get(t)) for t,_,_,sure,_ in observations]
    calendar = defaultdict(list)
    weekdays = defaultdict(list)
    for t,p,v in points:
        if p:
            date = datetime.fromtimestamp(t/1000,ZoneInfo('Europe/Berlin'))
            calendar['weekend' if date.weekday()>=5 else 'weekday'].append(p)
            weekdays[date.weekday(),date.hour].append(p)
    patterns = [dict(day=d,hour=h,samples=len(prices),median=median_low(prices))
                for (d,h),prices in weekdays.items() if len(prices)>=3]
    counts = {k:sum(r[4]==k for r in observations) for k in ('overview slot','snapshot','item API')}
    evidence = [(v,sure) for _,_,v,sure,_ in observations if sure is not None and v is not None]
    prices = sorted(p for t,p,v in points if p)
    spread = None
    if len(prices)>=6:
        spread = round(100*(prices[3*len(prices)//4]-prices[len(prices)//4])/median_low(prices),1)
    return dict(points=points, evidence=evidence_by_hour, timing=timing(points), spread=spread, sources=counts,
                labels=[r[4] for r in observations],patterns=patterns,detail=detail,
                coverage=sum(1 for r in observations if r[1]),daily=len(closes),
                dailyMedian=median_low(closes.values()) if closes else None,
                splitHours=len(evidence),sure=sum(b for a,b in evidence),inferred=sum(a-b for a,b in evidence),
                calendar={k:median_low(v) for k,v in calendar.items()},
                median=median_low(prices) if prices else None)


def materialize(db, item, now, hours):
    """Single commodity study. No current book, daily close or full-day look-ahead."""
    db.executescript("""
        CREATE TABLE quotes(snapshot_id INTEGER,item_id INTEGER,ask_copper INTEGER,next_ask_copper INTEGER,
            units INTEGER,listings INTEGER,depth5 INTEGER,median_copper INTEGER,estimated_sold_24h INTEGER,
            PRIMARY KEY(snapshot_id,item_id)) WITHOUT ROWID;
        CREATE TEMP VIEW items AS SELECT * FROM archive.items;
        CREATE TEMP TABLE hourly_seed(item,slot,learned,ask,sold);
        CREATE TEMP TABLE hourly_detail(item,t,learned,ask,sold,sure,hi,PRIMARY KEY(item,t)) WITHOUT ROWID;
        CREATE TEMP TABLE calendars(learned,payload);
        CREATE TEMP TABLE candles AS SELECT * FROM archive.candles WHERE 0;
    """)
    raw = db.execute("""SELECT t,ask,ask2,listed,listings,depth5,median,sold,sure,hi
        FROM archive.hourly_detail WHERE item=? AND t<=? AND learned<=? ORDER BY t""",(item,now,now)).fetchall()
    if not raw:
        raise ValueError("No cached API history for this item yet.")
    end = raw[-1][0]
    rows = []
    window = {}
    for key,(t,p,second,units,listings,depth,median,sold,sure,hi) in enumerate(raw,1):
        if t<=end-(hours+744)*g.HOUR:
            continue
        slot = t//g.HOUR
        window = {h:r for h,r in window.items() if slot-23<=h<slot}
        prices = [v[0] for v in window.values() if v[0]]
        window[slot]=(p,sold)
        vols = [v for _,v in window.values() if v is not None]
        db.execute("INSERT INTO quotes VALUES(?,?,?,?,?,?,?,?,?)",
                   (key,item,p,second,units,listings,depth,median,sum(vols) if vols else None))
        db.execute("INSERT INTO signals VALUES(?,?,?,?,?)",
                   (key,item,len(prices),median_low(prices) if prices else None,sold))
        db.execute("INSERT INTO hourly_detail VALUES(?,?,?,?,?,?,?)",(item,t,t,p,sold,sure,hi))
        rows.append((key,t,t))
    return rows


def persist_replay(path,db,settings):
    # A separate journal preserves read-only access to the market and live portfolios.
    trace = [(s,v,t,k,history.unpack(b)) for s,v,t,k,b in db.execute(
        'SELECT strategy,version,stamp,decided,payload FROM decisions ORDER BY seq')]
    payload = history.pack(dict(settings=settings,trace=trace))
    digest = hashlib.sha256(payload).hexdigest()
    with closing(sqlite3.connect(path.with_name(path.name+".replays.sqlite3"))) as journal, journal:
        journal.execute("CREATE TABLE IF NOT EXISTS runs(digest TEXT PRIMARY KEY, created INTEGER, payload BLOB)")
        journal.execute("INSERT OR IGNORE INTO runs VALUES(?,?,?)",(digest,int(time.time()),payload))
    return digest


def session_plan(rows, hours):
    """Match Berlin wall-clock visits to the last fresh observation already imported."""
    zone = ZoneInfo("Europe/Berlin")
    start, end = rows[0][1], rows[-1][1]
    used = set()
    visits = defaultdict(list)
    missed = 0
    index = -1
    for tick in range((start+g.HOUR-1)//g.HOUR*g.HOUR,end+1,g.HOUR):
        wall = datetime.fromtimestamp(tick//1000,zone)
        slot = (wall.date(),wall.hour)
        if wall.hour not in hours or slot in used:
            continue
        used.add(slot)
        while index+1<len(rows) and rows[index+1][2]<=tick:
            index += 1
        if index < 0 or tick-rows[index][1] >= g.STALE_AFTER:
            missed += 1
        else:
            visits[rows[index][0]].append(tick)
    return visits, dict(hours=list(hours),visits=len(used)-missed,missed=missed)


def prepare_replay(db, path, hours, now, item=0, *, since=None, min_count=2):
    tr.setup(db)
    db.execute("ATTACH DATABASE ? AS archive", (source(path),))
    db.execute("""CREATE TABLE snapshots(id INTEGER PRIMARY KEY, market TEXT, source_ms INTEGER,
                               UNIQUE(market,source_ms))""")
    if item:
        rows = materialize(db,item,now,hours)
    else:
        db.executescript("""
            CREATE TEMP VIEW hourly_detail AS SELECT * FROM archive.hourly_detail;
            CREATE TEMP VIEW hourly_seed AS SELECT * FROM archive.hourly_seed;
            CREATE TEMP VIEW candles AS SELECT * FROM archive.candles;
            CREATE TEMP VIEW calendars AS SELECT * FROM archive.calendars;
            CREATE TEMP VIEW quotes AS SELECT * FROM archive.quotes;
            CREATE TEMP VIEW signals AS SELECT s.* FROM archive.signals s
                LEFT JOIN archive.late_signals l ON l.snapshot=s.snapshot_id
                WHERE l.learned IS NULL OR l.learned<=(SELECT imported_ms FROM archive.snapshots
                                                     WHERE id=s.snapshot_id);
            CREATE TEMP VIEW items AS SELECT * FROM archive.items;
        """)
        rows = db.execute("""
            SELECT id,source_ms,imported_ms FROM archive.snapshots
            WHERE market=? AND source_ms<=? AND imported_ms<=? ORDER BY imported_ms,id
        """, (g.MARKET,now,now)).fetchall()
    if not rows:
        raise ValueError("No market history yet.")
    cutoff = max(t for key,t,seen in rows)-hours*g.HOUR if since is None else since
    valid = []
    for key,t,seen in rows:
        if valid and t <= valid[-1][1]:
            continue  # Late backfills must not change earlier decisions.
        if 0 <= seen-t < g.STALE_AFTER and t>cutoff-720*g.HOUR:
            valid.append((key,t,seen))
    stamps = [t for key,t,seen in valid if t>cutoff]
    if len(stamps)<min_count:
        raise ValueError("At least two fresh historical snapshots are needed.")
    return rows,valid,cutoff,stamps


def replay(path, hours, roi, now, item=0, deposit=0, *, journal=True, vendor=False, sessions=()):
    if sessions and (not vendor or len(sessions)>3 or len(set(sessions))!=len(sessions)
                     or any(type(h) is not int or not 0<=h<24 for h in sessions)):
        raise ValueError("Choose one to three distinct Berlin hours with historical deposits.")
    if vendor and (item or deposit):
        raise ValueError("Historical deposits require the full market and no flat override.")
    if hours not in WINDOWS or not 0 <= roi <= 100 or not 0<=deposit<=10000 or not 0<=item<2**31:
        raise ValueError("Invalid replay settings")
    rules = tr.Rules(min_roi=roi,lost_deposit=deposit)
    with closing(sqlite3.connect(":memory:", uri=True)) as db:
        rows,valid,cutoff,stamps = prepare_replay(db,path,hours,now,item)
        visits, schedule = session_plan([r for r in valid if r[1]>cutoff], sorted(sessions))
        accounts = {}
        curve = []
        reposts = defaultdict(int)
        for key,t,seen in valid:
            with db:
                db.execute("INSERT INTO snapshots VALUES(?,?,?)",(key,g.MARKET,t))
                if t<=cutoff:
                    continue
                events = [(t,seen,"observe" if sessions else None)]
                events.extend((tick,tick,"visit") for tick in visits.get(key,()))
                for at,known,phase in events:
                    # Keep delayed imports in arrival order on the session chart.
                    chart_time = known if sessions else at
                    if curve and curve[-1]["stamp"]==chart_time:
                        del curve[-len(tr.TRIAL):]
                    vendors = None
                    if vendor:
                        vendors = {} if phase=="observe" else tr.vendor_prices(db,key)
                    for scenario in tr.TRIAL:
                        p = tr._step(db,g.MARKET,at,g.STALE_AFTER,True,scenario,rules,
                                     known=known,vendors=vendors,phase=phase)
                        reposts[scenario] += sum(e["kind"]=="post" for e in p["listings"])
                        mark = tr.valuation(db,g.MARKET,scenario,at,p["cash"])
                        curve.append(dict(stamp=chart_time,scenario=scenario,equity=mark["equity"]))
                        if at == stamps[-1]:
                            lots = mark.pop("lots")
                            slow = sum(d["remaining"]>0 and at-d["opened"]>=24*g.HOUR for d in lots)
                            accounts[scenario] = dict(mark,locked=p["locked"],lost=p["lost"],
                                cohorts=risk.cohorts(lots),realized=p["realized"],tied=p["tied"],
                                slow=slow,lots=len(lots),cash=p["cash"],reposts=reposts[scenario])
        gaps = sum(max(0,b//g.HOUR-a//g.HOUR-1) for a,b in zip(stamps,stamps[1:]))
        settings = dict(engine=tr.ENGINE,vendor=vendor,schedule=schedule,market=g.MARKET,hours=hours,roi=roi,deposit=deposit,
                        item=item,inputs=valid,mode="reconstructed" if item else "as received")
        digest = persist_replay(path,db,settings) if journal else None
        return dict(item=item,vendor=vendor,schedule=schedule,deposit=deposit,audit=digest,accounts=accounts,curve=curve[::-1],start=stamps[0],end=stamps[-1],
                    count=len(stamps),missing=gaps,roi=roi,
                    excluded=sum(t>cutoff for k,t,seen in rows)-len(stamps))


def automatic_study(path, now):
    """One reconstructed item per overview. Read only the archive, reuse the replay journal."""
    with closing(sqlite3.connect(source(path), uri=True)) as db:
        row = db.execute("""SELECT q.stamp, q.item FROM history_queue q
            WHERE q.stamp=(SELECT max(source_ms) FROM snapshots WHERE market=?)
            AND q.status='ok' AND q.attempted<=?
            AND (SELECT count(*) FROM hourly_detail h WHERE h.item=q.item
                AND h.learned<=? AND h.t BETWEEN q.stamp-? AND q.stamp)>=24
            ORDER BY q.attempted,q.priority,q.item LIMIT 1""",
            (g.MARKET,now,now,168*g.HOUR)).fetchone()
    if not row or not 0 <= now-row[0] < g.STALE_AFTER:
        return None
    stamp,item = row
    with closing(sqlite3.connect(path.with_name(path.name+".replays.sqlite3"))) as journal:
        journal.execute("""CREATE TABLE IF NOT EXISTS studies(
            stamp INTEGER PRIMARY KEY, summary BLOB NOT NULL)""")
        saved = journal.execute("SELECT summary FROM studies WHERE stamp=?", (stamp,)).fetchone()
        if saved and tr.V2 in history.unpack(saved[0])["accounts"]:
            return history.unpack(saved[0])
        result = replay(path, 168, tr.Rules().min_roi, now, item)
        summary = dict(stamp=stamp, item=item, count=result["count"], missing=result["missing"],
                       end=result["end"], audit=result["audit"],
                       accounts={key:dict(capped=a["capped"], lots=a["lots"])
                                 for key,a in result["accounts"].items()})
        with journal:
            journal.execute("INSERT OR REPLACE INTO studies VALUES(?,?)", (stamp,history.pack(summary)))
        return summary
