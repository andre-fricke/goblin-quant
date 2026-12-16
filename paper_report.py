"""One consistent, read-only snapshot of all saved simulation portfolios."""

import sqlite3
from contextlib import closing

import goblinquant as g
import trading as tr
import history


def stamp(ms):
    return g.utc(ms)[:16].replace("T", " ") if ms is not None else "none"


def item_name(value):
    return " ".join((value or "Unknown").split()).replace("|", "/")[:100]


def calibration(db, now):
    """Compare mature Adaptive forecasts with simulated exits, including unsold inventory."""
    latest = db.execute("SELECT max(stamp) FROM paper_cycles WHERE market=? AND scenario='adaptive' AND stamp<=?",
                        (g.MARKET,now)).fetchone()[0]
    now = latest if latest is not None else 0
    lots = {}
    for opened,payload in db.execute("""SELECT stamp,payload FROM decisions
            WHERE strategy='adaptive' AND stamp BETWEEN ? AND ?""",(now-720*g.HOUR,now)):
        for deal in history.unpack(payload)["buys"]:
            lots[opened,deal["item"]] = deal
    mature = met = unknown = 0
    for (opened,item),d in lots.items():
        eta = d.get("etaHours")
        if not eta:
            unknown += 1
            continue
        if opened+eta*g.HOUR>now:
            continue
        mature += 1
        capital = db.execute("""SELECT sum(capital) FROM paper_fills
            WHERE market=? AND scenario='adaptive' AND item=? AND opened=? AND stamp<=?""",
            (g.MARKET,item,opened,opened+eta*g.HOUR)).fetchone()[0]
        met += (capital or 0)>=d["cost"]
    return f"Adaptive ETA · 30d | simulated full exits by ETA {met}/{mature} mature | unknown ETA {unknown}"


def render(path, now):
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.execute("BEGIN")
        state = g.status(db, now)
        summary = tr.comparison(db, g.MARKET, now)
        rules = tr.Rules()
        lines = [
            f"GoblinQuant {g.VERSION} | WoW Forever EU PvP Horde | {g.MARKET}",
            f"Saved paper trades only | UTC {stamp(now)} | Auto {'on' if summary['enabled'] else 'paused'}"
            f" | Last run {stamp(summary['last'])}",
            f"Snapshot: {state['state']}",
        ]
        if state["state"] != "empty":
            lines[-1] += (f" {state['snapshot_utc'][:16]} | age {state['age_minutes']} min"
                          f" | {state['items']} items | {state['listings']} auctions")
            info = state["history"]
            lines.append(f"Item API archive · {info['items']} items | last fetch {info['last']} | engine {tr.ENGINE}")
            lines.append(calibration(db,now))
            gaps = state["gaps"]
            lines.append(f"Estimated missing hours between imports: {sum(x['missing'] for x in gaps)}")
            for gap in gaps[-10:]:
                lines.append(f"Gap {gap['after_utc'][:16]} to {gap['before_utc'][:16]}: {gap['missing']}h")
            if len(gaps) > 10:
                lines.append("Only the last 10 gaps are listed.")
        lines.extend([
            f"Per portfolio: start {tr.money(rules.capital)}, reserve {tr.money(rules.reserve)}, "
            f"max/item {tr.money(rules.item_limit)}, fee {rules.fee}%, 24h deposits from v0.4.7.",
            "Realized P&L excludes unsold stock. Last ask is not a guaranteed sale price.",
            "Conservative: up to 10% of estimated hourly sales. Half weight for inferred units when split available. Optimistic: full fill at target.",
        ])
        trial = summary["trial"]
        lines.append("Capped = lower of ask and target after fee, plus cash and locked deposits. Vendor exit forfeits deposits.")
        for window in trial["exits"]:
            lines.append(f"Adaptive · {window['hours']}h full exits {window['sold']}/{window['total']} mature lots (30d)")
        start = stamp(trial["start"])+" UTC" if trial["start"] else "pending"
        lines.extend(["", f"Strategy comparison | Start {start} | {trial['runs']} runs | paper only",
                      "Equity = cash + locked deposits + latest asks net of fees. Missing prices = n/a.",
                      "Adaptive: 5g risk cap, 10g otherwise. Partial fills. Exit after 72h subject to volume."])
        def money(value):
            return tr.money(value) if value is not None else "n/a"
        for scenario, saved in {**trial["accounts"], **summary["accounts"]}.items():
            title = ("Comparison · " if scenario in tr.TRIAL else "") + scenario.removeprefix("week-").title()
            lines.extend(["", f"[{title}]",
                          f"Cash {tr.money(saved['cash'])} | available {tr.money(max(0, saved['cash']-rules.reserve))}"
                          f" | invested {tr.money(saved['tied'])} | realized {tr.money(saved['realized'])}"
                          f" | review {saved['review']}",
                          f"Deposits locked {money(saved['locked'])} | lost {money(saved['lost'])} (included in realized P&L)",
                          f"Capped {money(saved['capped'])} | vendor exit {money(saved['liquidation'])}",
                          f"Equity {money(saved['equity'])} | unrealized {money(saved['unrealized'])}"
                          f" | open capital age {saved['age']}h | sold capital held {saved['holding']}h"
                          .replace("Noneh", "n/a")])
            lines.append("Item | opened | bought/sold/left | buy/target/last ask (copper each) | net proceeds/realized (copper) | state | unrealized (copper) | deposits locked/lost (copper)")
            for d in saved["lots"]:
                if d["flags"]:
                    lines.append(f"Watch #{d['item']} · " + " · ".join(d["flags"]))
                qty, left = d["quantity"], d["remaining"]
                lines.append(f"{item_name(d['name'])} #{d['item']} | {stamp(d['opened'])} | {qty}/{qty-left}/{left}"
                             f" | {d['price']}/{d['target']}/{d['ask'] or '-'} | {d['proceeds']}/{d['realized']}"
                             f" | {d['action']} | {d['unrealized'] if d['unrealized'] is not None else 'n/a'} | {d['locked']}/{d['lost']}")
            bought, sold = saved["bought"], saved["sold"]
            rate = f"{100*sold/bought:.1f}%" if bought else "n/a"
            lines.append(f"{len(saved['lots'])} lots | units bought {bought}, sold {sold}, left {bought-sold} | sell-through {rate}")

        lines.append("Comparison equity in copper, UTC | Adaptive | Conservative | Optimistic")
        points = {}
        for row in trial["history"]:
            points.setdefault(row["stamp"], {})[row["scenario"]] = row["equity"]
        for t, values in sorted(points.items()):
            lines.append(stamp(t)+" | "+" | ".join(str(values[s]) if values[s] is not None else "-" for s in tr.TRIAL))
        lines.extend(["", f"Original portfolios, latest {tr.HISTORY_LIMIT} runs per portfolio, UTC",
                      "Snapshot | Conservative | Optimistic",
                      "Each cell: buys/fills/cash/invested/cumulative P&L (copper)"])
        cycles = {}
        for row in summary["history"]:
            cell = "/".join(str(row[k]) for k in ("buys","fills","cash","tied","realized"))
            cycles.setdefault(row["stamp"], {})[row["scenario"]] = cell
        for t, pair in sorted(cycles.items()):
            lines.append(stamp(t)+" | "+" | ".join(pair.get(s, "-") for s in tr.SCENARIOS))
        if not cycles:
            lines.append("No automatic runs recorded.")
        return "\n".join(lines)
