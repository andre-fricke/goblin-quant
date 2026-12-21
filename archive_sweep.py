"""Bounded local seven-day item replays. The live market database is read-only."""
from contextlib import closing
import logging
import sqlite3
import zlib

import goblinquant as g
import history
import market_lab
import trading as tr


def path_for(path):
    return path.with_name(path.name+".v3.sweep.sqlite3")


def next_item(path, now):
    """Run at most one item per call, once per UTC day. Resume after restarts."""
    day = now//history.DAY
    with closing(sqlite3.connect(market_lab.source(path), uri=True)) as db:
        eligible = [r[0] for r in db.execute("""
            SELECT h.item FROM hourly_detail h JOIN items i ON i.id=h.item
            WHERE h.t>? AND h.t<=? AND h.learned<=? AND h.item BETWEEN 1 AND 2147483647
              AND h.ask>0 AND h.sold IS NOT NULL
            GROUP BY h.item HAVING count(DISTINCT h.t/3600000)>=24 ORDER BY h.item
        """, (now-7*history.DAY,now,now))]
    with closing(sqlite3.connect(path_for(path))) as journal:
        journal.execute("""CREATE TABLE IF NOT EXISTS sweep(
            day INTEGER,item INTEGER,eligible INTEGER,finished INTEGER,summary BLOB,
            PRIMARY KEY(day,item))""")
        done = {r[0] for r in journal.execute("SELECT item FROM sweep WHERE day=?", (day,))}
        item = next((i for i in eligible if i not in done),None)
        if item is None:
            return False
        try:
            result = market_lab.replay(path,168,tr.Rules().min_roi,now,item,journal=False)
            summary = history.pack(dict(end=result["end"],count=result["count"],missing=result["missing"],
                accounts={s:dict(capped=a["capped"],lots=a["lots"],realized=a["realized"])
                          for s,a in result["accounts"].items()}))
        except (ValueError,TypeError,KeyError,OverflowError,sqlite3.IntegrityError):
            logging.exception("Cannot reconstruct item %s",item)
            summary = None
        with journal:
            journal.execute("INSERT OR IGNORE INTO sweep VALUES(?,?,?,?,?)",
                            (day,item,len(eligible),now,summary))
        return True


def progress(path, now, latest=False):
    """Compare only matched items with known marks. Keep idle strategies in the comparison."""
    if not path_for(path).is_file():
        return None
    try:
        with closing(sqlite3.connect(market_lab.source(path_for(path)),uri=True,timeout=.25)) as db:
            if not db.execute("SELECT 1 FROM sqlite_master WHERE name='sweep'").fetchone():
                return None
            rows = db.execute("""SELECT item,eligible,summary FROM sweep WHERE day=? AND finished<=?
                ORDER BY finished,item""",(now//history.DAY, (now//history.DAY+1)*history.DAY-1 if latest else now)).fetchall()
        if not rows:
            return None
        totals = {s:dict(delta=0,traded=0) for s in tr.TRIAL}
        failed = missing = valid = 0
        for item,_,blob in rows:
            if blob is None:
                failed += 1
                continue
            accounts = history.unpack(blob)["accounts"]
            if any(accounts[s]["capped"] is None for s in tr.TRIAL):
                missing += 1
                continue
            valid += 1
            for key,stats in totals.items():
                stats["traded"] += int(accounts[key]["lots"]>0)
                stats["delta"] += accounts[key]["capped"]-tr.Rules().capital
        for stats in totals.values():
            stats["meanPct"] = round(stats.pop("delta")*100/(tr.Rules().capital*valid),3) if valid else None
        return dict(done=len(rows),eligible=max(len(rows),rows[-1][1]),failed=failed,
                    missing=missing,valid=valid,accounts=totals)
    except (sqlite3.Error,OSError,ValueError,KeyError,TypeError,zlib.error):
        logging.exception("Archive sweep summary unavailable")
        return None


def portfolio_result(path, now):
    """Latest completed shared-budget study visible at this market time."""
    if not path_for(path).is_file():
        return None
    try:
        with closing(sqlite3.connect(market_lab.source(path_for(path)),uri=True,timeout=.25)) as db:
            if not db.execute("SELECT 1 FROM sqlite_master WHERE name='portfolios'").fetchone():
                return None
            row = db.execute("SELECT summary FROM portfolios WHERE end_ms<=? ORDER BY end_ms DESC LIMIT 1",
                             (now,)).fetchone()
            return history.unpack(row[0]) if row else None
    except (sqlite3.Error,OSError,ValueError,zlib.error):
        logging.exception("Portfolio summary unavailable")
        return None


def daily_portfolio(path, now):
    """Each strategy gets one budget across all observed quotes. Never invent absent hours."""
    previous = portfolio_result(path,now)
    # 0.5.4 did not persist the import cutoff. Rebuild that comparison once
    # before searching, even if a cached schedule already exists for today.
    if (previous and previous.get("schedules") and previous["day"] == now//history.DAY
            and previous["end"] <= previous.get("asOf",0) <= now):
        return previous
    with closing(sqlite3.connect(market_lab.source(path),uri=True)) as db:
        count = db.execute("""SELECT count(*) FROM snapshots WHERE market=? AND imported_ms<=?
            AND source_ms BETWEEN ? AND ? AND imported_ms-source_ms BETWEEN 0 AND ?""",
            (history.MARKET,now,now-7*history.DAY,now,g.STALE_AFTER-1)).fetchone()[0]
    if count < 24:
        return previous
    result = market_lab.replay(path,168,tr.Rules().min_roi,now,vendor=True,journal=False)
    summary = {k:result[k] for k in ("start","end","count","missing","excluded","accounts")}
    summary["schedules"] = []
    for hours in ((20,), (9,20)):
        run = market_lab.replay(path,168,tr.Rules().min_roi,now,vendor=True,journal=False,sessions=hours)
        if any(run[key]!=result[key] for key in ("start","end","count","missing","excluded")):
            raise ValueError("Market window changed during session comparison")
        summary["schedules"].append(dict(run["schedule"],accounts={
            name:{field:a[field] for field in ("capped","realized","lost","tied","lots","reposts")}
            for name,a in run["accounts"].items()}))
    summary["asOf"] = now
    summary["day"] = now//history.DAY
    with closing(sqlite3.connect(path_for(path))) as journal, journal:
        journal.execute("CREATE TABLE IF NOT EXISTS portfolios(day INTEGER PRIMARY KEY,end_ms INTEGER,summary BLOB)")
        journal.execute("INSERT OR REPLACE INTO portfolios VALUES(?,?,?)",
                        (summary["day"],summary["end"],history.pack(summary)))
    return summary
