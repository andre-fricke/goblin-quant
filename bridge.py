"""One-way, expiring commodity price checks for WoW Forever."""

import io
import sqlite3
import zipfile
from contextlib import closing
from pathlib import Path

import goblinquant as g
import trading as tr


def archive():
    folder = Path(__file__).with_name("ui") / "addon" / "GoblinQuant"
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w", zipfile.ZIP_DEFLATED) as out:
        for name in ("GoblinQuant.toc", "Check.lua", "GoblinQuant.lua"):
            body = (folder/name).read_bytes().replace(b"__VERSION__", g.VERSION.encode("ascii"))
            out.writestr("GoblinQuant/"+name, body)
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


def recommendations(path, now):
    # Independent reference budget keeps checks available even for fully invested portfolios.
    rules = tr.Rules()
    with closing(sqlite3.connect(path.resolve().as_uri()+"?mode=ro", uri=True)) as db:
        db.execute("BEGIN")
        latest = db.execute("SELECT id,source_ms FROM snapshots WHERE market=? "
                            "ORDER BY source_ms DESC LIMIT 1", (g.MARKET,)).fetchone()
        if not latest or not 0 <= now-latest[1] or now//1000 >= (latest[1]+g.STALE_AFTER)//1000:
            raise ValueError("No fresh snapshot. Wait for the next import.")
        key, stamp = latest
        deals, _ = tr.screen(db,key,rules,rules.capital-rules.reserve,set())
        result = []
        for deal in deals:
            if deal["quantity"] > 100000 or deal["item"] > 2147483647:
                continue
            code, expires = encode(deal,stamp,now)
            result.append(dict(deal,code=code,check=batch([deal],stamp,now),expires=expires))
        return dict(stamp=stamp, deals=result, batch=batch(result,stamp,now) if result else None)
