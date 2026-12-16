"""Read-only portfolio diagnostics. Never used to size or execute orders."""
from statistics import median_low

import history
from history import HOUR, DAY, MARKET


def exits(db, now):
    """Fixed-horizon full exits. Include unsold and partially sold lots in the denominator."""
    end = db.execute("""SELECT max(stamp) FROM paper_cycles
        WHERE market=? AND scenario='adaptive' AND stamp<=?""", (MARKET, now)).fetchone()[0]
    if end is None:
        return []
    sample = []
    for item, opened, capital in db.execute("""SELECT item,opened,quantity*cost_each
            FROM paper_positions WHERE market=? AND scenario='adaptive' AND opened BETWEEN ? AND ?""",
            (MARKET, end-30*DAY, end)):
        released = 0
        closed = None
        for stamp, value in db.execute("""SELECT stamp,capital FROM paper_fills
                WHERE market=? AND scenario='adaptive' AND item=? AND opened=? AND stamp<=?
                ORDER BY stamp""", (MARKET, item, opened, end)):
            released += value
            if released >= capital:
                closed = stamp-opened
                break
        sample.append((end-opened, closed))
    result = []
    for hours in (24, 48, 72):
        mature = [elapsed for age, elapsed in sample if age >= hours*HOUR]
        hits = sorted(t for t in mature if t is not None and t <= hours*HOUR)
        n = len(mature)
        result.append(dict(hours=hours, total=n, sold=len(hits),
                           percent=round(100*len(hits)/n, 1) if n else None,
                           medianHours=round(hits[(n-1)//2]/HOUR, 1) if n and len(hits)*2 >= n else None))
    return result


def signals(db, item, stamp, known, ask):
    points = history.points(db, item, stamp, 721, known)
    prior = [(t,p) for t,p,*_ in points if t//HOUR < stamp//HOUR and p]
    recent = [p for t,p in prior if stamp-t <= DAY]
    flags = []
    if len(recent) >= 12 and ask and ask >= 2*median_low(recent):
        flags.append("Ask spike ≥2× 24h median")
    windows = db.execute("SELECT payload FROM calendars WHERE learned<=? ORDER BY learned DESC LIMIT 1",
                         (known,)).fetchone()
    events = [(a,b) for kind,a,b in history.unpack(windows[0]) if kind == "event"] if windows else []
    if any(a <= stamp < b for a,b in events):
        groups = [{}, {}]
        for t,p in prior:
            inside = any(a <= t < b for a,b in events)
            groups[inside].setdefault(t//DAY, []).append(p)
        if all(len(group) >= 3 for group in groups):
            base, event = [median_low([median_low(v) for v in group.values()]) for group in groups]
            if abs(event-base)*100 >= 25*base:
                flags.append("Event prices elevated" if event > base else "Event prices depressed")
    return flags


def annotate(db, accounts, now):
    stamp = db.execute("SELECT max(source_ms) FROM snapshots WHERE market=?", (MARKET,)).fetchone()[0]
    cache = {}
    for account in accounts.values():
        for lot in account["lots"]:
            flags = []
            if lot["remaining"] and stamp:
                item = lot["item"]
                if item not in cache:
                    cache[item] = signals(db, item, stamp, now, lot["ask"])
                flags = cache[item].copy()
                if lot["ask"] and lot["ask"] > lot["target"]:
                    flags.append("Above exit target")
            lot["flags"] = flags
