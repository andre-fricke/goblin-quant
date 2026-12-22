"""One-way, expiring commodity price checks for WoW Forever."""

import io
import json
from functools import lru_cache
import sqlite3
import zipfile
from contextlib import closing
from pathlib import Path

import goblinquant as g
import trading as tr
import history


def archive():
    folder = Path(__file__).with_name("ui") / "addon" / "GoblinQuant"
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w", zipfile.ZIP_DEFLATED) as out:
        # The installed TOC defines both the download and the Mac sync package.
        toc = folder / "GoblinQuant.toc"
        modules = {"Probe" + name: folder.parent / "GoblinQuantProbe" / name
                   for name in ("Lot.lua", "Mail.lua")}
        modules["Probe.lua"] = folder.parent / "GoblinQuantProbe" / "Probe.lua"
        names = [line.strip() for line in toc.read_text(encoding="utf-8").splitlines()
                 if line.strip() and not line.startswith("#")]
        for name in [toc.name, *names]:
            source = modules.get(name, folder / name)
            body = source.read_bytes().replace(b"__VERSION__", g.VERSION.encode("ascii"))
            out.writestr("GoblinQuant/" + name, body)
    return data.getvalue()


def encode(deal, stamp, now):
    item, qty, cap = (deal[k] for k in ("item", "quantity", "price"))
    if not (0 < item <= 2147483647 and 0 < qty <= 100000 and
            0 < cap and cap*qty <= tr.Rules().item_limit):
        raise ValueError("Invalid commodity check")
    created = now//1000
    expires = min(created+600, (stamp+g.STALE_AFTER)//1000)
    if not stamp <= now or expires <= created:
        raise ValueError("Snapshot expired")
    data = f"GQ1:{g.MARKET}:{stamp//1000}:{created}:{expires}:{item}:{qty}:{cap}"
    return checksum(data), expires


def checksum(data):
    check = 0
    for byte in data.encode("ascii"):
        check = (check*31+byte)%65521
    return f"{data}:{check}"


def batch(deals, stamp, now):
    if not 1 <= len(deals) <= 256:
        raise ValueError("Invalid list size")
    rows = []
    seen = set()
    for d in deals:
        _, expires = encode(d,stamp,now)
        if d["item"] in seen or not 1 <= d["target"] <= 200000:
            raise ValueError("Invalid list entry")
        seen.add(d["item"])
        rows.append(f"{d['item']}:{d['quantity']}:{d['price']}:{d['target']}")
    return checksum(f"GQ2:{g.MARKET}:{stamp//1000}:{now//1000}:{expires}:" + ",".join(rows))


def metrics(db, d, stamp):
    """Estimate fills per 1000 hours at target, using the conservative fill rule."""
    observed = history.points(db,d["item"],stamp,720,2**63-1)
    for window in (168,720):
        prices = [p for t,p,*_ in observed if p and 0<stamp//g.HOUR-t//g.HOUR<=window]
        if len(prices)>=window*3//4:
            d["target"] = min(d["target"],sorted(prices)[(len(prices)-1)//2])
    rows = [(p,v if sure is None or v is None else (v+sure)//2)
            for t,p,v,sure,_ in reversed(observed) if p and stamp//g.HOUR-t//g.HOUR<72]
    prices = sorted(p for p,v in rows)
    n = len(prices)
    known = [(p,v) for p,v in rows if v is not None]
    rate = 0
    if len(known) >= 6:
        units = sum(v//10 for p,v in known if p >= d["target"])
        rate = min(1000000000, units*1000//len(known))
    risky = n < 6 or rate == 0
    if n >= 6:
        mid = prices[(n-1)//2]
        risky |= (prices[3*n//4]-prices[n//4])*100 >= 15*mid or rows[0][0]*10 < 9*mid
    return dict(ask=rows[0][0],risk=int(risky),rate=rate)


def plan_code(deals, stamp, now, decision=None):
    created = now//1000
    expires = min(created+600,(stamp+g.STALE_AFTER)//1000)
    if not 1 <= len(deals) <= 24 or stamp > now or expires <= created:
        raise ValueError("Invalid plan size or time")
    rows = []
    seen = set()
    for d in deals:
        item,qty,cap,target,ask,risk,rate = values = tuple(
            d[k] for k in ("item","quantity","price","target","ask","risk","rate"))
        if not (all(type(v) is int for v in values) and 1 <= item <= 2147483647
                and 1 <= qty <= 100000 and 1 <= ask <= cap and qty*cap <= 5000000
                and 1 <= target <= 10000000 and risk in (0,1)
                and 0 <= rate <= 1000000000 and item not in seen):
            raise ValueError("Invalid allocation candidate")
        seen.add(item)
        rows.append(":".join(map(str,values)))
    if decision:
        return checksum(f"GQ4:{g.MARKET}:{stamp//1000}:{created}:{expires}:{decision}:"+",".join(rows))
    return checksum(f"GQ3:{g.MARKET}:{stamp//1000}:{created}:{expires}:"+",".join(rows))


def recommendations(path, now):
    # Rank by gross opportunity. User-specific fees, ROI and caps apply in the addon.
    rules = tr.Rules(item_limit=500*tr.GOLD, min_roi=0, fee=0)
    with closing(sqlite3.connect(path.resolve().as_uri()+"?mode=ro", uri=True)) as db:
        db.execute("BEGIN")
        latest = db.execute("SELECT id,source_ms FROM snapshots WHERE market=? "
                            "ORDER BY source_ms DESC LIMIT 1", (g.MARKET,)).fetchone()
        if not latest or not 0 <= now-latest[1] or now//1000 >= (latest[1]+g.STALE_AFTER)//1000:
            raise ValueError("No fresh snapshot. Wait for the next import.")
        key, stamp = latest
        deals, _ = tr.screen(db,key,rules,24*rules.item_limit,set())
        result = []
        expires = min(now//1000+600,(stamp+g.STALE_AFTER)//1000)
        for deal in deals:
            if deal["item"] > 2147483647:
                continue
            deal.update(metrics(db,deal,stamp))
            if deal["target"]<=deal["price"]:
                continue
            deal["quantity"] = min(deal["quantity"],100000)
            if deal["rate"]:
                deal["quantity"] = min(deal["quantity"],72*deal["rate"]//1000)
                if not deal["quantity"]:
                    continue
            deal["cost"] = deal["quantity"]*deal["price"]
            deal["profit"] = deal["quantity"]*(deal["target"]-deal["price"])
            result.append(dict(deal,check=plan_code([deal],stamp,now),expires=expires))
            if len(result)==24:
                break
        return dict(stamp=stamp, deals=result, batch=plan_code(result,stamp,now) if result else None)


def source(db):
    row = db.execute("SELECT source FROM ah_checks WHERE market=?", (g.MARKET,)).fetchone()
    return row[0] if row else "general"


def set_source(path, value):
    if value not in ("general",tr.V3):
        raise ValueError("Invalid AH list")
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("""INSERT INTO ah_checks(market,source) VALUES(?,?)
                      ON CONFLICT(market) DO UPDATE SET source=excluded.source""",(g.MARKET,value))


def decision_plan(db, stamp, seq=None):
    # Reuse the committed decision, never a new preview after those purchases.
    row = db.execute("""SELECT d.seq,d.decided,d.version,d.payload,s.id FROM decisions d
        JOIN paper_cycles c ON c.stamp=d.stamp AND c.scenario=d.strategy AND c.processed=d.decided
        JOIN snapshots s ON s.source_ms=c.stamp AND s.market=c.market
        WHERE c.market=? AND d.strategy=? AND d.stamp=? ORDER BY d.seq DESC LIMIT 1""",
        (g.MARKET,tr.V3,stamp)).fetchone()
    if not row or (seq is not None and row[0]!=seq):
        return None
    key,decided,engine,blob,snapshot = row
    audit = history.unpack(blob)
    rules = audit["params"]
    deals = []
    for d in audit["buys"]:
        ask = db.execute("SELECT ask_copper FROM quotes WHERE snapshot_id=? AND item_id=?",
                         (snapshot,d["item"])).fetchone()
        deals.append(dict(item=d["item"],name=d["name"],price=d["price"],quantity=d["quantity"],
                          target=d["target"],deposit=d["deposit"],ask=ask[0] if ask else None,
                          risk=int(d["limit"]<rules["item_limit"]),rate=min(d["rateMilli"] or 0,10**9)))
    available = audit["cash"] + sum(d["cost"]+d["deposit"] for d in audit["buys"]) - rules["reserve"]
    return dict(strategy=tr.V3,market=g.MARKET,stamp=stamp,decision=key,decided=decided,
                engine=engine,ruleVersion=audit["strategyVersion"],paperAvailable=max(0,available),
                reserve=rules["reserve"],deals=deals)


def checks(path, now, selected=None):
    with closing(sqlite3.connect(path.resolve().as_uri()+"?mode=ro",uri=True)) as db:
        db.execute("BEGIN")
        selected = selected or source(db)
        if selected=="general":
            return dict(recommendations(path,now),strategy=selected)
        stamp = db.execute("SELECT max(source_ms) FROM snapshots WHERE market=?",(g.MARKET,)).fetchone()[0]
        if not stamp or stamp>now or now//1000 >= (stamp+g.STALE_AFTER)//1000:
            raise ValueError("Wait for a fresh market snapshot.")
        plan = decision_plan(db,stamp)
        if not plan:
            return dict(strategy=tr.V3,stamp=stamp,deals=[],batch=None,pending=True)
        deals = plan["deals"]
        plan["omitted"] = max(0,len(deals)-24)
        del deals[24:]
        for d in deals:
            d["expires"] = min(now//1000+600,(stamp+g.STALE_AFTER)//1000)
        plan["batch"] = plan_code(deals,stamp,now,plan["decision"]) if deals else None
        return plan


@lru_cache(maxsize=4)
def general_count(path, stamp, learned):
    # Avoid a market-wide rescan on every menu tick. Refresh on new evidence.
    return len(recommendations(path,stamp)["deals"])


def price_status(path, now):
    """Short read-only summary for the menu and the trading desk."""
    with closing(sqlite3.connect(path.resolve().as_uri()+"?mode=ro",uri=True)) as db:
        db.execute("BEGIN")
        selected = source(db)
        stamp = db.execute("SELECT max(source_ms) FROM snapshots WHERE market=?",(g.MARKET,)).fetchone()[0]
        v3 = selected==tr.V3
        def status(state,title,count=None):
            badge = {"ready":f"🟢 {count}", "empty":"⚪", "checked":"✓"}.get(state,"…")
            return dict(state=state,title=title,count=count,badge=badge,stamp=stamp,source=selected)
        if not stamp or now<stamp or now//1000 >= (stamp+g.STALE_AFTER)//1000:
            return status("stale","Wait for fresh market data")
        if v3:
            plan = decision_plan(db,stamp)
            if not plan:
                if not tr.automatic(db,g.MARKET):
                    return status("paused","V3 paused · Resume in Settings")
                return status("pending","Waiting for the V3 decision")
            latest = db.execute("SELECT latest FROM ah_checks WHERE market=?",(g.MARKET,)).fetchone()
            if latest and latest[0]:
                last = json.loads(latest[0])
                if (last["stamp"]==stamp and last["decision"]==plan["decision"]
                        and last["counts"]["unchecked"]==0 and last["deals"]):
                    return status("checked","V3 price check complete · See results",0)
            n = min(24,len(plan["deals"]))
        else:
            n = general_count(path,stamp,db.execute("SELECT max(learned) FROM detail_fetch").fetchone()[0])
        if not n:
            return status("empty","No AH visit needed",0)
        return status("ready",f"{n} item{'s' if n!=1 else ''} to price-check at the AH",n)
