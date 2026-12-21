"""Offline screening and isolated paper portfolios. All money is integer copper."""

from statistics import median_low
import hashlib
import json
from collections import Counter
from dataclasses import dataclass, asdict
import history
import diagnostics
import adaptive_v2
import risk

ENGINE = "0.4.7"

SCENARIOS = ("conservative", "optimistic")
HISTORY_LIMIT = 200
# Keep the original database keys so existing portfolios continue in place.
V2 = "adaptive-v2"
V3, CRATES = "adaptive-v3", "waylaid-crates"
EXPERIMENTS = (V2, V3, CRATES)
ADAPTIVE = ("adaptive", *EXPERIMENTS)
TRIAL = ("adaptive", "week-conservative", "week-optimistic", *EXPERIMENTS)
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
    lost_deposit: int = 0


def setup(db):
    db.executescript("""
        CREATE TABLE IF NOT EXISTS paper_deposits(
            market TEXT, scenario TEXT, item INTEGER, opened INTEGER,
            vendor INTEGER, posted INTEGER, locked INTEGER NOT NULL CHECK(locked>=0),
            lost INTEGER NOT NULL CHECK(lost>=0),
            PRIMARY KEY(market,scenario,item,opened),
            FOREIGN KEY(market,scenario,item,opened)
                REFERENCES paper_positions ON DELETE CASCADE
        ) WITHOUT ROWID;
        CREATE TABLE IF NOT EXISTS decisions(
            seq INTEGER PRIMARY KEY, strategy TEXT, version TEXT, stamp INTEGER,
            decided INTEGER, payload BLOB NOT NULL);
        CREATE TABLE IF NOT EXISTS paper_fills(
            market TEXT, scenario TEXT, item INTEGER, opened INTEGER, stamp INTEGER,
            capital INTEGER NOT NULL, PRIMARY KEY(market,scenario,item,opened,stamp)
        ) WITHOUT ROWID;
        CREATE TABLE IF NOT EXISTS paper_marks(
            market TEXT, scenario TEXT, stamp INTEGER, equity INTEGER,
            PRIMARY KEY(market,scenario,stamp)
        ) WITHOUT ROWID;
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


def adaptive_limits(db, market, stamp, row, rules, known=None):
    """Only earlier price slots known when making the decision."""
    known = stamp if known is None else known
    obs = history.points(db,row[0],stamp,721,known)
    slots = [(stamp//HOUR-t//HOUR,p,v,sure) for t,p,v,sure,_ in reversed(obs)
             if p and t//HOUR<stamp//HOUR]
    recent = [p for h,p,v,sure in slots if h<=8]
    if len(recent)<6:
        return "insufficient recent API coverage"
    if median_low(recent[:3])*100 <= median_low(recent[3:])*90:
        return "falling trend"
    prices = sorted(p for h,p,v,sure in slots if h<=24)
    mid = median_low(prices)
    if row[2]*100 < mid*60 or row[2]*100 < median_low(recent[:3])*70:
        return "sudden price drop"
    band = sorted(recent)
    spread = (band[(len(band)-1)*3//4]-band[(len(band)-1)//4])*100//median_low(band)
    if spread>30:
        return "volatile prices"
    medians = {}
    for days in (7,30):
        period = [p for h,p,v,sure in slots if h<=days*24]
        if len(period)>=days*18 and slots[-1][0]>=days*24-1:
            medians[str(days)] = median_low(period)
    prior = [p for h,p,v,sure in slots if 24<h<=168]
    trend = (mid*100//median_low(prior)-100) if len(prior)>=72 else None
    if trend is not None and trend<=-20:
        return "sustained decline"
    closes = history.daily_closes(db,row[0],stamp,known)
    long_mid = median_low(closes.values()) if len(closes)>=30 else None
    target = min([row[5],row[8],*medians.values()])
    volumes = [v for h,p,v,sure in slots if h<=8 and v is not None]
    volume = sum(volumes)
    cap = min(200,row[6]//50,volume//10)
    if not cap:
        return "insufficient recent sales"
    # Reduce reliance on unconfirmed flow when method 2 evidence exists.
    known_flow = [(p,v,sure) for h,p,v,sure in slots if h<=168 and v is not None]
    fills = sum((v if sure is None else (v+sure)//2)//10 for p,v,sure in known_flow if p>=target)
    hits = sum(p>=target and v>=10 for p,v,sure in known_flow)
    rate = fills*1000//max(1,len(known_flow))
    if len(known_flow)>=24 and rate:
        cap = min(cap,rate*72//1000)
        if not cap:
            return "capital tied beyond 72h"
    if not rate:
        cap = min(cap,20)
    regimes = history.context(db,obs,stamp,known)
    context_risk = any(v["median"] and target*100>v["median"]*115 for v in regimes.values())
    risky = (context_risk or spread>=15 or "7" not in medians or len(volumes)<6 or not rate
             or long_mid and target*100>long_mid*130 or trend is not None and abs(trend)>=15)
    return dict(limit=min(rules.item_limit,5*GOLD if risky else 10*GOLD),cap=cap,
                medians=medians,spread=spread,trendPct=trend,annualDailyMedian=long_mid,
                calendar=regimes,contextRisk=context_risk,observations=len(slots),flowHours=len(known_flow),fillHours=hits,rateMilli=rate)


def adjusted(row, rules, available, limits):
    if not limits:
        return candidate(row, rules, available)
    values = list(row)
    values[4] = min(row[4], limits["cap"])
    values[5] = min([row[5], *limits["medians"].values()])
    result = candidate(values, rules, min(available, limits["limit"]))
    if isinstance(result, dict):
        result.update(limits)
        rate = limits["rateMilli"]
        eta = (result["quantity"]*1000+rate-1)//rate if rate else None
        probability = (limits["fillHours"]+1)*100//(limits["flowHours"]+2)
        if "etaFactorPct" in limits:
            result["rawEtaHours"] = eta
            if eta:
                eta = (eta*limits["etaFactorPct"]+99)//100
            if limits["eventRisk"]:
                probability = probability*3//4
        result["etaHours"] = eta
        result["hitFrequencyPct"] = probability
        if limits["contextRisk"]:
            probability = probability*3//4
        result["score"] = (result["profit"]*probability*10000 //
                           ((100+limits["spread"])*(6+(eta or 72))))
    return result


def vendor_prices(db, snapshot):
    row = db.execute("SELECT extras FROM overview_data WHERE snapshot=?", (snapshot,)).fetchone()
    if not row:
        return {}
    return {item: sell for item, _, sell, *_ in history.unpack(row[0])["rows"]
            if type(sell) is int and sell >= 0}


def deposit(vendor, units):
    """One 24h listing. Round once on the remaining stack."""
    return max(1, vendor * units * 3 // 5) if units else 0


def affordable(available, price, vendor):
    # price*n + floor(3*vendor*n/5) <= available, with a 1c minimum.
    return max(0,min((available-1)//price, (5*available+4)//(5*price+3*vendor)))


def screen_rows(db, snapshot):
    return db.execute("""
        SELECT q.item_id, i.name, q.ask_copper, q.next_ask_copper, q.depth5,
               q.median_copper, q.estimated_sold_24h, s.samples, s.reference
        FROM quotes q JOIN items i ON i.id=q.item_id
        LEFT JOIN signals s USING(snapshot_id,item_id) WHERE q.snapshot_id=?
    """, (snapshot,))


def screen(db, snapshot, rules, available, held, adaptive=None, known=None, vendors=None, model=None,
           scenario=None, positions=(), cache=None, reasons=None):
    experimental = scenario in (V3, CRATES)
    exposure = Counter()
    samples = {} if cache is None else cache.setdefault("samples",{})
    if experimental:
        for pos in positions:
            exposure[risk.group(pos["name"])] += pos["cost"]

    def evaluate(row, limits, budget):
        category = risk.group(row[1])
        if category != "Other":
            room = rules.capital//5-exposure[category]
            if room < row[2]:
                return "group exposure"
            budget = min(budget, room)
        if vendors is not None:
            vendor = vendors.get(row[0])
            if vendor is None:
                return "unknown vendor value"
            ceiling = row[2]*105//100
            price = ceiling if row[3] is not None and row[3]<=ceiling else row[2]
            cap = affordable(available,price,vendor)
            budget = min(budget,cap*price)
        deal = adjusted(row,rules,budget,limits)
        if isinstance(deal,str):
            if category != "Other" and room < available and deal == "profit or budget too low":
                return "group exposure"
            return deal
        key = (row[0],deal["target"])
        if key not in samples:
            samples[key] = risk.capacity(db,*key,adaptive[1],known)
        def loss(left):
            return deposit(vendor,left) if vendors is not None else rules.lost_deposit*left
        deal.update(risk.estimate(deal,samples[key],loss))
        if not deal["windows"]:
            return "insufficient listing history"
        if deal["expectedNet"] <= 0:
            return "deposit risk"
        deal["score"] = deal["expectedNet"]
        return deal

    skipped = Counter()
    ranked = []
    if cache is not None and "rows" not in cache:
        # Even with a full budget, a failed basic screen cannot pass at a smaller size.
        cache["rows"] = [row for row in screen_rows(db,snapshot)
                         if row[0] in vendors and isinstance(candidate(row,rules,rules.item_limit),dict)]
        cache["limits"] = {}
    for row in (screen_rows(db,snapshot) if cache is None else cache["rows"]):
        if scenario == CRATES and risk.group(row[1]) != "Waylaid Crates":
            skipped["outside crate strategy"] += 1
            continue
        result = "already held" if row[0] in held else candidate(row, rules, available)
        limits = None
        if adaptive and isinstance(result, dict):
            if cache is not None and row[0] in cache["limits"]:
                limits = cache["limits"][row[0]]
            else:
                limits = adaptive_limits(db, *adaptive, row, rules, known)
                if cache is not None:
                    cache["limits"][row[0]] = limits
            if model and isinstance(limits, dict):
                limits = adaptive_v2.size(limits, model, row[8])
            result = limits if isinstance(limits, str) else adjusted(row, rules, available, limits)
        if experimental and isinstance(result,dict):
            result = evaluate(row,limits,available)
        if isinstance(result, str):
            if reasons is not None:
                reasons[row[0]] = result
            skipped[result] += 1
        else:
            ranked.append((-result.get("score",result["profit"]), -result["roi"], row[0], row, limits))
    picks = []
    for _, _, _, row, limits in sorted(ranked):
        deal = evaluate(row,limits,available) if experimental else adjusted(row, rules, available, limits)
        if vendors is not None and isinstance(deal, dict):
            vendor = vendors.get(row[0])
            if vendor is None:
                skipped["unknown vendor value"] += 1
                continue
            price = deal["price"]
            cap = affordable(available,price,vendor)
            if cap < deal["quantity"]:
                deal = adjusted(row, rules, cap*price, limits)
            if isinstance(deal, dict):
                deal.update(vendor=vendor, deposit=deposit(vendor, deal["quantity"]))
                available -= deal["deposit"]
        if isinstance(deal, str):
            if reasons is not None:
                reasons[row[0]] = deal
            skipped[deal] += 1
        else:
            available -= deal["cost"]
            if experimental:
                exposure[deal["group"]] += deal["cost"]
            picks.append(deal)
    return picks, skipped


def update_listings(db, market, scenario, stamp, rules, vendors, events, *, online=True):
    """Expire outstanding collateral. Repost only when a snapshot is available."""
    free = portfolio(db, market, scenario, stamp, rules)["available"]
    rows = db.execute("""
        SELECT p.item,p.opened,p.remaining,d.vendor,d.posted,d.locked,coalesce(d.lost,0)
        FROM paper_positions p LEFT JOIN paper_deposits d USING(market,scenario,item,opened)
        WHERE p.market=? AND p.scenario=? AND p.remaining>0 AND p.opened<=?
        ORDER BY p.opened,p.item
    """, (market,scenario,stamp)).fetchall()
    for item, opened, left, vendor, posted, locked, lost in rows:
        review = scenario not in ADAPTIVE and stamp-opened >= HORIZON
        if posted is not None:
            expires = posted+history.DAY
            # REVIEW stops relisting, but a paid listing runs to its expiry.
            if expires > stamp:
                continue
            lost += locked
            events.append(dict(kind="expiry", item=item, opened=opened, stamp=expires,
                               remaining=left, loss=locked))
            posted, locked = None, 0
        if vendor is None:
            vendor = vendors.get(item)
        if online and not review and vendor is not None:
            amount = deposit(vendor, left)
            if amount <= free:
                posted, locked = stamp, amount
                free -= amount
                events.append(dict(kind="post", item=item, opened=opened, stamp=stamp,
                                   remaining=left, vendor=vendor, locked=locked))
        if not review and posted is None:
            events.append(dict(kind="waiting",item=item,opened=opened,stamp=stamp,
                               reason="offline" if not online else "vendor unknown" if vendor is None else "reserve"))
        db.execute("INSERT OR REPLACE INTO paper_deposits VALUES(?,?,?,?,?,?,?,?)",
                   (market,scenario,item,opened,vendor,posted,locked or 0,lost))


def settle_paper(db, market, scenario, stamp, rules, vendors, events, known, *, online=True):
    sales = []
    # Walk observed snapshots in order even when manual settlement spans several.
    first = db.execute("""SELECT min(checked) FROM paper_positions
        WHERE market=? AND scenario=? AND remaining>0""", (market,scenario)).fetchone()[0]
    if first is None:
        return sales
    times = db.execute("""SELECT source_ms FROM snapshots
        WHERE market=? AND source_ms>? AND source_ms<=? ORDER BY source_ms""",
        (market,first,stamp)).fetchall()
    for (t,) in times:
        # Never charge legacy lots for intervals before the first upgraded run.
        prices = vendors if t == stamp else {}
        update_listings(db, market, scenario, t, rules, prices, events, online=online)
        sales.extend(settle(db, market, scenario, t, rules, known, paper=True))
        db.execute("""UPDATE paper_positions SET checked=?
            WHERE market=? AND scenario=? AND remaining>0 AND checked<?""",
            (t,market,scenario,t))
    return sales


def reprice(target, cost, fee, age, ask):
    floor = (cost*100+99-fee)//(100-fee) if age < HORIZON else 1
    return min(target, max(floor, ask))


def visit_listings(db, market, scenario, now, rules, vendors, events, snapshot):
    """Expire and repost at the visit, without reselling against an earlier quote."""
    update_listings(db, market, scenario, now, rules, vendors, events)
    for event in events:
        if event["kind"] != "post":
            continue
        key = market,scenario,event["item"],event["opened"]
        target,cost,fee,ask = db.execute("""
            SELECT p.target,p.cost_each,p.fee,q.ask_copper FROM paper_positions p
            LEFT JOIN quotes q ON q.item_id=p.item AND q.snapshot_id=?
            WHERE p.market=? AND p.scenario=? AND p.item=? AND p.opened=?
        """,(snapshot,*key)).fetchone()
        age = now-event["opened"]
        if scenario in ADAPTIVE and ask and age >= history.DAY:
            target = reprice(target,cost,fee,age,ask)
        db.execute("""UPDATE paper_positions SET checked=?,target=?
            WHERE market=? AND scenario=? AND item=? AND opened=?""",(now,target,*key))


def settle(db, market, scenario, now, rules=Rules(), known=None, paper=False, imports=None, fill_divisor=10, ledger=None):
    """Use only subsequent observations. Expired positions keep tying up cash."""
    sales = []
    holdings = db.execute("""
        SELECT item,opened,checked,remaining,target,fee,cost_each FROM paper_positions
        WHERE market=? AND scenario=? AND remaining>0
    """, (market, scenario)).fetchall()
    for item, opened, checked, left, target, fee, cost in holdings:
        if paper:
            if checked >= now:
                continue
            vendor, posted, locked = db.execute("""SELECT vendor,posted,locked FROM paper_deposits
                WHERE market=? AND scenario=? AND item=? AND opened=?""",
                (market,scenario,item,opened)).fetchone()
            if posted is None:
                continue
        proceeds = 0
        for stamp, ask, sold in db.execute("""
            SELECT h.source_ms, q.ask_copper, s.sold_hour FROM snapshots h
            JOIN quotes q ON q.snapshot_id=h.id
            LEFT JOIN signals s USING(snapshot_id,item_id)
            WHERE h.market=? AND q.item_id=? AND h.source_ms>? AND h.source_ms<=?
            ORDER BY h.source_ms
        """, (market, item, checked, now if scenario in ADAPTIVE else min(now, opened + HORIZON))):
            if imports is not None:
                # A batch of offline observations ends at expiry, even across a gap.
                if stamp >= posted + history.DAY:
                    break
                known = imports[stamp]
            periods = (stamp-opened)//(24*HOUR) - (checked-opened)//(24*HOUR)
            if not paper and periods and rules.lost_deposit:
                loss = periods*left*rules.lost_deposit
                proceeds -= loss
                sales.append(dict(item=item,stamp=stamp,quantity=0,proceeds=-loss,kind="expiry"))
            checked = stamp
            # A changed target becomes executable only at a later observation.
            standing = target
            if scenario in ADAPTIVE and ask and stamp-opened >= 24*HOUR and (not paper or posted == stamp):
                target = reprice(target,cost,fee,stamp-opened,ask)
            if (paper and posted == stamp) or not ask or ask < standing:
                continue
            detail = None
            if scenario in ("optimistic","week-optimistic"):
                filled = left
            else:
                detail = db.execute("""SELECT sure,hi FROM hourly_detail
                    WHERE item=? AND t=? AND learned<=?""",(item,stamp,now if known is None else known)).fetchone()
                if detail and detail[1] is not None and detail[1]<standing:
                    continue
                flow = sold or 0
                if detail and detail[0] is not None:
                    flow = (flow+min(flow,detail[0]))//2
                filled = min(left,flow//fill_divisor)
            if not filled:
                continue
            net = filled * (standing * (100-fee)//100)
            sales.append(dict(item=item, stamp=stamp, quantity=filled, proceeds=net,
                              ask=ask,target=standing,sold=sold,fee=fee))
            if ledger is not None:
                ledger.sale(stamp,opened,item,filled,net-filled*cost,detail)
            if scenario in TRIAL:
                db.execute("INSERT INTO paper_fills VALUES(?,?,?,?,?,?)",
                           (market,scenario,item,opened,stamp,filled*cost))
            proceeds += net
            left -= filled
            if paper:
                balance = deposit(vendor, left)
                sales[-1]["refund"] = locked-balance
                db.execute("""UPDATE paper_deposits SET locked=?,posted=?
                    WHERE market=? AND scenario=? AND item=? AND opened=?""",
                    (balance,posted if left else None,market,scenario,item,opened))
            if not left:
                break
        db.execute("""
            UPDATE paper_positions SET target=?, checked=?, remaining=?, proceeds=proceeds+?
            WHERE market=? AND scenario=? AND item=? AND opened=?
        """, (target, checked, left, proceeds, market, scenario, item, opened))
    return sales


def action_for(scenario, age, waiting=False):
    if waiting and (scenario in ADAPTIVE or age < HORIZON):
        return "WAIT DEPOSIT"
    if age >= HORIZON:
        return "EXIT" if scenario in ADAPTIVE else "REVIEW"
    return "REPRICE" if scenario in ADAPTIVE and age >= 24*HOUR else "HOLD"


def portfolio(db, market, scenario, now, rules):
    cash = rules.capital
    tied = 0
    positions = []
    for item, name, opened, qty, price, target, left, proceeds, waiting in db.execute("""
        SELECT p.item,i.name,p.opened,p.quantity,p.cost_each,p.target,p.remaining,p.proceeds,
               d.item IS NOT NULL AND d.posted IS NULL
        FROM paper_positions p JOIN items i ON i.id=p.item
        LEFT JOIN paper_deposits d USING(market,scenario,item,opened)
        WHERE p.market=? AND p.scenario=? ORDER BY p.opened,p.item
    """, (market, scenario)):
        cash += proceeds - qty * price
        tied += left * price
        if left:
            positions.append(dict(item=item, name=name or str(item), remaining=left,
                                  target=target, cost=left*price, opened=opened,
                                  action=action_for(scenario, now-opened, waiting)))
    locked, lost = db.execute("""SELECT coalesce(sum(locked),0),coalesce(sum(lost),0)
        FROM paper_deposits WHERE market=? AND scenario=?""",(market,scenario)).fetchone()
    cash -= locked+lost
    return dict(cash=cash, tied=tied, locked=locked, lost=lost,
                realized=cash+tied+locked-rules.capital,
                available=max(0, cash-rules.reserve), positions=positions)


class PreviewChanged(Exception):
    pass


def preview_id(report, scenario):
    payload = json.dumps([scenario, report], sort_keys=True).encode()
    return hashlib.sha256(payload).hexdigest()


def run(db, market, now, stale_after, execute=False, scenario="conservative", rules=Rules(),
        expected=None):
    if scenario not in SCENARIOS and (execute or scenario not in TRIAL):
        raise ValueError("Invalid scenario")
    with db:
        db.execute("BEGIN IMMEDIATE")
        report = _step(db, market, now, stale_after, execute, scenario, rules, expected)
        if not execute:
            db.rollback()
        return report


def _step(db, market, now, stale_after, execute, scenario, rules, expected=None, known=None, vendors=None, *, phase=None, cache=None, reasons=None):
    """Apply one scenario inside the caller's SQLite transaction."""
    latest = db.execute("""
        SELECT id,source_ms FROM snapshots WHERE market=? ORDER BY source_ms DESC LIMIT 1
    """, (market,)).fetchone()
    stamp = latest[1] if latest else None
    sales, events = [], []
    replay = known is not None and vendors is None  # Legacy flat-loss replay only.
    fresh = latest and 0 <= now-stamp < stale_after
    if fresh and not replay and vendors is None:
        vendors = vendor_prices(db, latest[0])
    if phase == "visit" and fresh:
        visit_listings(db,market,scenario,now,rules,vendors,events,latest[0])
        stamp = now
    elif replay:
        sales = settle(db,market,scenario,now,rules,known)
    elif fresh and (execute or scenario not in TRIAL):
        sales = settle_paper(db,market,scenario,stamp,rules,vendors,events,now if known is None else known,
                             online=phase != "observe")
    account = portfolio(db, market, scenario, now, rules)
    reason = None
    picks, skipped = [], {}
    model = None
    if not fresh:
        reason = "stale or future snapshot" if latest else "no snapshots"
    elif phase == "observe":
        reason = "outside session"
    else:
        held = {p["item"] for p in account["positions"]}
        adaptive = None
        if scenario in ADAPTIVE:
            adaptive = (market, latest[1])
            cooldown = {row[0] for row in db.execute("""
                SELECT item FROM paper_positions WHERE market=? AND scenario=?
                AND remaining=0 AND checked>?
            """, (market, scenario, stamp-24*HOUR))}
            held.update(cooldown)
        cutoff = now if known is None else known
        if scenario in EXPERIMENTS:
            model = adaptive_v2.calibration(db,market,stamp,cutoff)
        picks, skipped = screen(db, latest[0], rules, account["available"], held, adaptive, cutoff, vendors, model, scenario, account["positions"], cache, reasons)
        if reasons is not None and adaptive:
            for item in cooldown:
                if reasons.get(item) == "already held":
                    reasons[item] = "24h cooldown"
    preview = dict(account, listings=events, sales=sales, stamp=stamp, deals=picks, skipped=dict(skipped), reason=reason)
    if expected is not None and preview_id(preview, scenario) != expected:
        raise PreviewChanged()
    if execute:
        db.executemany("""
            INSERT INTO paper_positions(market,scenario,item,opened,quantity,cost_each,
                target,fee,checked,remaining) VALUES(?,?,?,?,?,?,?,?,?,?)
        """, ((market, scenario, d["item"], stamp, d["quantity"], d["price"],
               d["target"], rules.fee, stamp, d["quantity"]) for d in picks))
        if not replay:
            db.executemany("INSERT INTO paper_deposits VALUES(?,?,?,?,?,?,?,0)",
                ((market,scenario,d["item"],stamp,d["vendor"],stamp,d["deposit"]) for d in picks))
        account = portfolio(db, market, scenario, now, rules)
        audit = dict(params=asdict(rules),depositModel="flat" if replay else "vendor-24h",
                     listings=events,locked=account["locked"],
                     lost=account["lost"],realized=account["realized"],buys=picks,events=sales,skipped=dict(skipped),
                     reason=reason,positions=account["positions"],cash=account["cash"])
        if phase:
            audit.update(phase=phase,source=latest[1])
        if model:
            audit["calibration"] = model
            audit["strategyVersion"] = "0.5.2" if scenario == V2 else "0.5.3"
        db.execute("INSERT INTO decisions(strategy,version,stamp,decided,payload) VALUES(?,?,?,?,?)",
                   (scenario,ENGINE,stamp,now if known is None else known,history.pack(audit)))
    return dict(preview, **account)

def automatic(db, market):
    setting = db.execute("SELECT enabled FROM paper_settings WHERE market=?", (market,)).fetchone()
    return setting is None or bool(setting[0])


def cycle(db, market, now, stale_after, enabled=None):
    """Commit all portfolios and their checkpoint together, once per fresh snapshot."""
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
        key = db.execute("SELECT id FROM snapshots WHERE market=? AND source_ms=?", (market,stamp)).fetchone()[0]
        vendors = vendor_prices(db, key)
        for scenario in SCENARIOS + TRIAL:
            result = _step(db, market, now, stale_after, True, scenario, Rules(), vendors=vendors)
            db.execute("INSERT INTO paper_cycles VALUES(?,?,?,?,?,?,?,?,?)", (
                market, stamp, scenario, now, len(result["deals"]), len(result["sales"]),
                result["cash"], result["tied"], result["realized"]))
            if scenario in TRIAL:
                metrics = valuation(db, market, scenario, stamp, result["cash"])
                db.execute("INSERT INTO paper_marks VALUES(?,?,?,?)",
                           (market, scenario, stamp, metrics["equity"]))
        return True


def valuation(db, market, scenario, now, cash):
    lots = []
    bought = sold = weight = duration = 0
    unrealized = 0
    collateral = 0
    capped = liquidation = cash
    for item,name,opened,qty,left,cost,target,fee,ask,proceeds,checked,locked,lost,waiting,vendor in db.execute("""
        SELECT p.item,i.name,p.opened,p.quantity,p.remaining,p.cost_each,p.target,p.fee,
               q.ask_copper,p.proceeds,p.checked,coalesce(d.locked,0),coalesce(d.lost,0),
               d.item IS NOT NULL AND d.posted IS NULL,d.vendor
        FROM paper_positions p JOIN items i ON i.id=p.item
        LEFT JOIN paper_deposits d USING(market,scenario,item,opened)
        LEFT JOIN quotes q ON q.item_id=p.item AND q.snapshot_id=(
            SELECT id FROM snapshots WHERE market=? ORDER BY source_ms DESC LIMIT 1)
        WHERE p.market=? AND p.scenario=? ORDER BY p.remaining>0 DESC,p.opened DESC,p.item
    """, (market,market,scenario)):
        bought += qty
        sold += qty-left
        # Capital-weighted age of inventory still tied up.
        duration += left*cost*max(0, now-opened)
        weight += left*cost
        change = left*((ask or 0)*(100-fee)//100-cost) if ask or not left else None
        unrealized = None if change is None or unrealized is None else unrealized+change
        # Mark upside only to the standing exit price. Vendor exit forfeits collateral.
        capped_net = min(ask, target)*(100-fee)//100 if ask else None
        if left and capped_net is None:
            capped = None
        if capped is not None:
            capped += locked + left*(capped_net or 0)
        if left and vendor is None:
            liquidation = None
        if liquidation is not None:
            liquidation += left*(vendor or 0)
        collateral += locked
        realized = proceeds-(qty-left)*cost-lost
        lots.append(dict(item=item, name=name or str(item), opened=opened, quantity=qty,
                         remaining=left, cappedNet=capped_net, cost=left*cost, price=cost, target=target, ask=ask,
                         locked=locked, lost=lost, realized=realized, unrealized=change, proceeds=proceeds,
                         action=action_for(scenario, now-opened, waiting) if left else "CLOSED"))
    released, held_ms = db.execute("""
        SELECT sum(capital),sum(1.0*capital*(stamp-opened)) FROM paper_fills
        WHERE market=? AND scenario=?
    """, (market,scenario)).fetchone()
    return dict(holding=round(held_ms/released/HOUR, 1) if released else None,
                capped=capped, liquidation=liquidation, lots=lots, bought=bought, sold=sold, unrealized=unrealized,
                age=round(duration/weight/HOUR, 1) if weight else None,
                equity=None if unrealized is None else cash+weight+collateral+unrealized)


def trial_summary(db, market, accounts):
    start, runs = db.execute("""
        SELECT min(stamp),count(*) FROM paper_cycles WHERE market=? AND scenario='adaptive'
    """, (market,)).fetchone()
    marks = [dict(stamp=t,scenario=s,buys=b,fills=f,cash=c,tied=i,realized=r,equity=e)
               for t,s,b,f,c,i,r,e in db.execute("""
                   SELECT stamp,scenario,buys,fills,cash,tied,realized,equity
                   FROM paper_marks JOIN paper_cycles USING(market,scenario,stamp)
                   WHERE market=? ORDER BY stamp DESC,scenario LIMIT ?
               """, (market,HISTORY_LIMIT*len(TRIAL)))]
    for name in EXPERIMENTS:
        account = accounts[name]
        account["start"], account["runs"] = db.execute(
            "SELECT min(stamp),count(*) FROM paper_cycles WHERE market=? AND scenario=?", (market,name)).fetchone()
        last = db.execute("SELECT payload FROM decisions WHERE strategy=? ORDER BY seq DESC LIMIT 1",(name,)).fetchone()
        account["model"] = history.unpack(last[0]).get("calibration") if last else None
    return dict(start=start, runs=runs, history=marks, accounts=accounts)


def comparison(db, market, now):
    last = db.execute("SELECT max(processed) FROM paper_cycles WHERE market=?", (market,)).fetchone()[0]
    accounts = {}
    for scenario in SCENARIOS + TRIAL:
        p = portfolio(db, market, scenario, now, Rules())
        accounts[scenario] = dict(locked=p["locked"], lost=p["lost"], realized=p["realized"], tied=p["tied"], cash=p["cash"],
                                  review=sum(x["action"] == "REVIEW" for x in p["positions"]))
        accounts[scenario].update(valuation(db, market, scenario, now, p["cash"]))
    diagnostics.annotate(db, accounts, now)
    trial = trial_summary(db, market, {s: accounts.pop(s) for s in TRIAL})
    trial["exits"] = diagnostics.exits(db, now)
    for name in EXPERIMENTS:
        trial["accounts"][name]["exits"] = diagnostics.exits(db, now, name)
    for name, account in trial["accounts"].items():
        account["cohorts"] = risk.cohorts(account["lots"])
        account["performance"] = diagnostics.performance(db, name, account, now)
    history = [dict(stamp=t, scenario=s, buys=b, fills=f, cash=c, tied=i, realized=r)
               for t,s,b,f,c,i,r in db.execute("""
                   SELECT stamp,scenario,buys,fills,cash,tied,realized FROM paper_cycles
                   WHERE market=? AND scenario IN ('conservative','optimistic') ORDER BY stamp DESC,scenario LIMIT ?
               """, (market,HISTORY_LIMIT*len(SCENARIOS)))]
    return dict(enabled=automatic(db, market), last=last, trial=trial, accounts=accounts, history=history)


def display(report, scenario, execute, utc):
    print(f"EU PvP Horde | {scenario} | simulation only | 5% assumed fee, 24h deposits")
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
