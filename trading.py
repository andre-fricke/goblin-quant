"""Offline screening and isolated paper portfolios. All money is integer copper."""

import hashlib
import json
from collections import Counter
from dataclasses import dataclass

SCENARIOS = ("conservative", "optimistic")
GOLD = 10_000
HOUR = 3_600_000
HORIZON = 72 * HOUR


@dataclass(frozen=True)
class Rules:
    capital: int = 100 * GOLD
    reserve: int = 20 * GOLD
    item_limit: int = 10 * GOLD
    min_profit: int = 3000
    min_roi: int = 20
    fee: int = 5


def setup(db):
    db.executescript("""
        CREATE TABLE IF NOT EXISTS paper_settings(
            market TEXT PRIMARY KEY, enabled INTEGER NOT NULL CHECK(enabled IN (0,1)));
        CREATE TABLE IF NOT EXISTS paper_cycles(
            market TEXT NOT NULL, stamp INTEGER NOT NULL, scenario TEXT NOT NULL,
            processed INTEGER NOT NULL, buys INTEGER NOT NULL, fills INTEGER NOT NULL,
            cash INTEGER NOT NULL, tied INTEGER NOT NULL, realized INTEGER NOT NULL,
            PRIMARY KEY(market,stamp,scenario)
        ) WITHOUT ROWID;
        CREATE TABLE IF NOT EXISTS signals(
            snapshot_id INTEGER NOT NULL, item_id INTEGER NOT NULL,
            samples INTEGER NOT NULL, reference INTEGER, sold_hour INTEGER,
            PRIMARY KEY(snapshot_id,item_id),
            FOREIGN KEY(snapshot_id,item_id) REFERENCES quotes(snapshot_id,item_id)
        ) WITHOUT ROWID;
        CREATE TABLE IF NOT EXISTS paper_positions(
            market TEXT NOT NULL, scenario TEXT NOT NULL, item INTEGER NOT NULL,
            opened INTEGER NOT NULL, quantity INTEGER NOT NULL, cost_each INTEGER NOT NULL,
            target INTEGER NOT NULL, fee INTEGER NOT NULL, checked INTEGER NOT NULL,
            remaining INTEGER NOT NULL, proceeds INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY(market,scenario,item,opened)
        ) WITHOUT ROWID;
    """)


def signals(items, rows):
    for item in items:
        if item.get("nc"):
            continue
        prices = item.get("s")
        volumes = item.get("v")
        # Never include the current price in its own historical benchmark.
        history = []
        aligned = (isinstance(prices, list) and len(prices) == 24
                   and prices[-1] == rows[item["id"]][1][0])
        if aligned:
            history = sorted(p for p in prices[:-1] if type(p) is int and 0 < p < 2**63)
        sold = volumes[-1] if aligned and isinstance(volumes, list) and len(volumes) == 24 else None
        if type(sold) is not int or not 0 <= sold < 2**63:
            sold = None
        yield (item["id"], len(history), history[(len(history)-1)//2] if history else None, sold)


def money(copper):
    g, rest = divmod(abs(copper), GOLD)
    return f"{'-' if copper < 0 else ''}{g}g {rest//100:02}s {rest%100:02}c"


def candidate(row, rules, available):
    item, name, ask, second, depth, median, volume, samples, reference = row
    if not ask:
        return "no active listing"
    if samples is None:
        return "non-commodity or legacy data"
    if samples < 12 or not reference or not median:
        return "insufficient history or median"
    if not depth:
        return "unknown price depth"
    if not volume or volume < 10:
        return "low or unknown turnover"
    target = min(reference, median)
    # depth5 is an aggregate, not a count at the minimum ask.
    ceiling = ask * 105 // 100
    price = ask if second is None or second > ceiling else ceiling
    if target > 2 * price:
        return "extreme spread, review manually"
    if price > rules.item_limit:
        return "item limit"
    if price > available:
        return "remaining budget"
    quantity = min(depth, volume // 10, rules.item_limit // price, available // price)
    cost = price * quantity
    # Round the fee up per unit so partial fills cannot improve rounding.
    net = target * (100 - rules.fee) // 100
    profit = net * quantity - cost
    if profit * 100 < rules.min_roi * cost:
        return "ROI below threshold"
    if profit < rules.min_profit:
        return "profit below threshold" if available >= rules.item_limit else "profit or budget too low"
    return dict(item=item, name=name or str(item), quantity=quantity, price=price,
                cost=cost, target=target, profit=profit, roi=profit*100//cost,
                samples=samples, reference=reference, depth=depth, volume=volume)


def screen(db, snapshot, rules, available, held):
    skipped = Counter()
    ranked = []
    for row in db.execute("""
        SELECT q.item_id, i.name, q.ask_copper, q.next_ask_copper, q.depth5,
               q.median_copper, q.estimated_sold_24h, s.samples, s.reference
        FROM quotes q JOIN items i ON i.id=q.item_id
        LEFT JOIN signals s USING(snapshot_id,item_id) WHERE q.snapshot_id=?
    """, (snapshot,)):
        result = "already held" if row[0] in held else candidate(row, rules, available)
        if isinstance(result, str):
            skipped[result] += 1
        else:
            ranked.append((-result["profit"], -result["roi"], row[0], row))
    picks = []
    for _, _, _, row in sorted(ranked):
        deal = candidate(row, rules, available)
        if isinstance(deal, str):
            skipped[deal] += 1
        else:
            available -= deal["cost"]
            picks.append(deal)
    return picks, skipped


def settle(db, market, scenario, now):
    """Use only subsequent observations. Expired positions keep tying up cash."""
    sales = []
    holdings = db.execute("""
        SELECT item,opened,checked,remaining,target,fee FROM paper_positions
        WHERE market=? AND scenario=? AND remaining>0
    """, (market, scenario)).fetchall()
    for item, opened, checked, left, target, fee in holdings:
        proceeds = 0
        for stamp, ask, sold in db.execute("""
            SELECT h.source_ms, q.ask_copper, s.sold_hour FROM snapshots h
            JOIN quotes q ON q.snapshot_id=h.id
            LEFT JOIN signals s USING(snapshot_id,item_id)
            WHERE h.market=? AND q.item_id=? AND h.source_ms>? AND h.source_ms<=?
            ORDER BY h.source_ms
        """, (market, item, checked, min(now, opened + HORIZON))):
            checked = stamp
            if not ask or ask < target:
                continue
            filled = left if scenario == "optimistic" else min(left, (sold or 0)//10)
            if not filled:
                continue
            net = filled * (target * (100-fee)//100)
            sales.append(dict(item=item, stamp=stamp, quantity=filled, proceeds=net))
            proceeds += net
            left -= filled
            if not left:
                break
        db.execute("""
            UPDATE paper_positions SET checked=?, remaining=?, proceeds=proceeds+?
            WHERE market=? AND scenario=? AND item=? AND opened=?
        """, (checked, left, proceeds, market, scenario, item, opened))
    return sales


def portfolio(db, market, scenario, now, rules):
    cash = rules.capital
    tied = 0
    positions = []
    for item, name, opened, qty, price, target, left, proceeds in db.execute("""
        SELECT p.item,i.name,p.opened,p.quantity,p.cost_each,p.target,p.remaining,p.proceeds
        FROM paper_positions p JOIN items i ON i.id=p.item
        WHERE p.market=? AND p.scenario=? ORDER BY p.opened,p.item
    """, (market, scenario)):
        cash += proceeds - qty * price
        tied += left * price
        if left:
            positions.append(dict(item=item, name=name or str(item), remaining=left,
                                  target=target, cost=left*price, opened=opened,
                                  action="REVIEW" if now >= opened+HORIZON else "HOLD"))
    return dict(cash=cash, tied=tied, realized=cash+tied-rules.capital,
                available=max(0, cash-rules.reserve), positions=positions)


class PreviewChanged(Exception):
    pass


def preview_id(report, scenario):
    payload = json.dumps([scenario, report], sort_keys=True).encode()
    return hashlib.sha256(payload).hexdigest()


def run(db, market, now, stale_after, execute=False, scenario="conservative", rules=Rules(),
        expected=None):
    if scenario not in SCENARIOS:
        raise ValueError("Invalid scenario")
    with db:
        db.execute("BEGIN IMMEDIATE")
        report = _step(db, market, now, stale_after, execute, scenario, rules, expected)
        if not execute:
            db.rollback()
        return report


def _step(db, market, now, stale_after, execute, scenario, rules, expected=None):
    """Apply one scenario inside the caller's SQLite transaction."""
    sales = settle(db, market, scenario, now)
    account = portfolio(db, market, scenario, now, rules)
    latest = db.execute("""
        SELECT id,source_ms FROM snapshots WHERE market=? ORDER BY source_ms DESC LIMIT 1
    """, (market,)).fetchone()
    stamp = latest[1] if latest else None
    reason = None
    picks, skipped = [], {}
    if not latest or not 0 <= now-stamp < stale_after:
        reason = "stale or future snapshot" if latest else "no snapshots"
    else:
        held = {p["item"] for p in account["positions"]}
        picks, skipped = screen(db, latest[0], rules, account["available"], held)
    preview = dict(account, sales=sales, stamp=stamp, deals=picks, skipped=dict(skipped), reason=reason)
    if expected is not None and preview_id(preview, scenario) != expected:
        raise PreviewChanged()
    if execute:
        db.executemany("""
            INSERT INTO paper_positions(market,scenario,item,opened,quantity,cost_each,
                target,fee,checked,remaining) VALUES(?,?,?,?,?,?,?,?,?,?)
        """, ((market, scenario, d["item"], stamp, d["quantity"], d["price"],
               d["target"], rules.fee, stamp, d["quantity"]) for d in picks))
        account = portfolio(db, market, scenario, now, rules)
    return dict(preview, **account)

def automatic(db, market):
    setting = db.execute("SELECT enabled FROM paper_settings WHERE market=?", (market,)).fetchone()
    return setting is None or bool(setting[0])


def cycle(db, market, now, stale_after, enabled=None):
    """Commit both portfolios and their checkpoint together, once per fresh snapshot."""
    with db:
        db.execute("BEGIN IMMEDIATE")
        if enabled is not None:
            db.execute("INSERT OR REPLACE INTO paper_settings VALUES(?,?)", (market, int(enabled)))
        if not automatic(db, market):
            return False
        stamp = db.execute("SELECT max(source_ms) FROM snapshots WHERE market=?", (market,)).fetchone()[0]
        if stamp is None or not 0 <= now-stamp < stale_after:
            return False
        if db.execute("SELECT 1 FROM paper_cycles WHERE market=? AND stamp>=?", (market, stamp)).fetchone():
            return False
        for scenario in SCENARIOS:
            result = _step(db, market, now, stale_after, True, scenario, Rules())
            db.execute("INSERT INTO paper_cycles VALUES(?,?,?,?,?,?,?,?,?)", (
                market, stamp, scenario, now, len(result["deals"]), len(result["sales"]),
                result["cash"], result["tied"], result["realized"]))
        return True


def comparison(db, market, now):
    last = db.execute("SELECT max(processed) FROM paper_cycles WHERE market=?", (market,)).fetchone()[0]
    accounts = {}
    for scenario in SCENARIOS:
        p = portfolio(db, market, scenario, now, Rules())
        accounts[scenario] = dict(realized=p["realized"], tied=p["tied"], cash=p["cash"],
                                  review=sum(x["action"] == "REVIEW" for x in p["positions"]))
    history = [dict(stamp=t, scenario=s, buys=b, fills=f, cash=c, tied=i, realized=r)
               for t,s,b,f,c,i,r in db.execute("""
                   SELECT stamp,scenario,buys,fills,cash,tied,realized FROM paper_cycles
                   WHERE market=? ORDER BY stamp DESC,scenario LIMIT 336
               """, (market,))]
    return dict(enabled=automatic(db, market), last=last, accounts=accounts, history=history)


def display(report, scenario, execute, utc):
    print(f"EU PvP Horde | {scenario} | simulation only | 5% assumed fee, no deposits")
    if not execute:
        print("Preview only: projected settlements and picks are not saved.")
    if report["stamp"]:
        print("Snapshot", utc(report["stamp"]))
    print(" | ".join(f"{key}: {money(report[key])}" for key in ("cash","tied","realized","available")))
    for sale in report["sales"]:
        print(f"SIMULATED SALE #{sale['item']} x{sale['quantity']} | net {money(sale['proceeds'])}"
              f" | {utc(sale['stamp'])}")
    if report["reason"]:
        print("No new trades:", report["reason"])
    print("New simulated purchases" if execute else "Watchlist (preview only)")
    for deal in report["deals"]:
        print(f"  {deal['name']} #{deal['item']} x{deal['quantity']} | max {money(deal['price'])} each"
              f" | total {money(deal['cost'])} | target {money(deal['target'])} each"
              f" | potential +{money(deal['profit'])} ({deal['roi']}%)"
              f" | {deal['samples']} prior asks, depth {deal['depth']}, est. 24h volume {deal['volume']}")
    print(f"{len(report['deals'])} picks | total cost {money(sum(d['cost'] for d in report['deals']))}")
    for reason, count in sorted(report["skipped"].items()):
        print(f"  {count:5} skipped: {reason}")
    for pos in report["positions"]:
        print(f"{pos['action']} {pos['name']} x{pos['remaining']} | tied {money(pos['cost'])}"
              f" | target {money(pos['target'])} each | review {utc(pos['opened']+HORIZON)}")
