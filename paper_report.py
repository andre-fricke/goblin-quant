"""One consistent, read-only snapshot of all saved simulation portfolios."""

import sqlite3
import zlib
from contextlib import closing

import goblinquant as g
import trading as tr
import history
import archive_sweep
import visit_search
import visit_audit
import validation


def stamp(ms):
    return g.utc(ms)[:16].replace("T", " ") if ms is not None else "none"


def item_name(value):
    return " ".join((value or "Unknown").split()).replace("|", "/")[:100]


def calibration(db, now, scenario="adaptive"):
    """Compare mature Adaptive forecasts with simulated exits, including unsold inventory."""
    latest = db.execute("SELECT max(stamp) FROM paper_cycles WHERE market=? AND scenario=? AND stamp<=?",
                        (g.MARKET,scenario,now)).fetchone()[0]
    now = latest if latest is not None else 0
    lots = {}
    for opened,payload in db.execute("""SELECT stamp,payload FROM decisions
            WHERE strategy=? AND stamp BETWEEN ? AND ?""",(scenario,now-720*g.HOUR,now)):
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
            WHERE market=? AND scenario=? AND item=? AND opened=? AND stamp<=?""",
            (g.MARKET,scenario,item,opened,opened+eta*g.HOUR)).fetchone()[0]
        met += (capital or 0)>=d["cost"]
    return f"{scenario.replace('-',' ').title()} ETA · 30d | simulated full exits by ETA {met}/{mature} mature | unknown ETA {unknown}"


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
            for item, attempted, reason in db.execute("""SELECT item,attempted,status FROM history_queue
                    WHERE stamp BETWEEN ? AND ? AND attempted IS NOT NULL AND status NOT IN ('ok','fetching','pending')
                    ORDER BY attempted DESC LIMIT 8""", (now-24*g.HOUR,now)):
                lines.append(f"Item API error #{item} | attempted {stamp(attempted)} UTC | {item_name(reason)}")
            lines.append(calibration(db,now))
            lines.append(calibration(db,now,tr.V2))
            lines.extend(studies(path,now))
            study = archive_sweep.portfolio_result(path,now)
            if study:
                lines.append(f"Shared market replay | 100g per strategy | historical deposits | {stamp(study['start'])} to {stamp(study['end'])} UTC"
                             f" | {study['count']} snapshots | {study['missing']} gaps | {study['excluded']} excluded")
                for name,a in study["accounts"].items():
                    capped = tr.money(a["capped"]) if a["capped"] is not None else "n/a"
                    lines.append(f"Portfolio {name} | capped {capped} | realized {tr.money(a['realized'])}"
                                 f" | lost {tr.money(a['lost'])} | locked {tr.money(a['locked'])} | {a['lots']} lots")
                for plan in study.get("schedules",[]):
                    hours = " + ".join(f"{h:02d}:00" for h in plan["hours"])
                    lines.append(f"Session replay {hours} Berlin | {plan['visits']} visits | {plan['missed']} missed"
                                 " | same market and capital | sales continue offline")
                    for name,a in plan["accounts"].items():
                        capped = tr.money(a["capped"]) if a["capped"] is not None else "n/a"
                        lines.append(f"Session {name} | capped {capped} | realized {tr.money(a['realized'])}"
                                     f" | lost {tr.money(a['lost'])} | tied {tr.money(a['tied'])}"
                                     f" | {a['lots']} lots | {a['reposts']} reposts")
            lines.extend(visit_search.report(visit_search.latest(path,now)))
            lines.extend(validation.report(validation.latest(path,now)))
            lines.extend(visit_audit.report(visit_audit.latest(path,now)))
            sweep = archive_sweep.progress(path,now,latest=True)
            if sweep:
                lines.append(f"Daily archive sweep · {sweep['done']}/{sweep['eligible']} items"
                             f" | matched {sweep['valid']} | unpriced {sweep['missing']} | failed {sweep['failed']}"
                             " | independent 100g runs, 7d, 0c deposit")
                for name,stats in sweep["accounts"].items():
                    mean = str(stats['meanPct'])+'%' if stats['meanPct'] is not None else 'n/a'
                    lines.append(f"Sweep {name} | mean capped return {mean} | traded {stats['traded']} items")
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
        v2 = trial["accounts"][tr.V2]
        model = v2["model"]
        lines.append(f"Adaptive V2 · independent 100g start {stamp(v2['start'])} UTC | {v2['runs']} runs")
        if model:
            lines.append(f"V2 ETA factor {model['etaFactorPct']}% | {model['calibrationLots']} baseline lots")
        for window in v2["exits"]:
            lines.append(f"Adaptive V2 · {window['hours']}h full exits {window['sold']}/{window['total']} mature lots")
        start = stamp(trial["start"])+" UTC" if trial["start"] else "pending"
        lines.extend(["", f"Strategy comparison | Start {start} | {trial['runs']} runs | paper only",
                      "Equity = cash + locked deposits + latest asks net of fees. Missing prices = n/a.",
                      "Adaptive: 5g risk cap, 10g otherwise. Partial fills. Exit after 72h subject to volume."])
        def money(value):
            return tr.money(value) if value is not None else "n/a"
        for scenario, saved in {**trial["accounts"], **summary["accounts"]}.items():
            title = ("Comparison · " if scenario in tr.TRIAL else "") + scenario.removeprefix("week-").replace("-"," ").title()
            lines.extend(["", f"[{title}]",
                          f"Cash {tr.money(saved['cash'])} | available {tr.money(max(0, saved['cash']-rules.reserve))}"
                          f" | invested {tr.money(saved['tied'])} | realized {tr.money(saved['realized'])}"
                          f" | review {saved['review']}",
                          f"Deposits locked {money(saved['locked'])} | lost {money(saved['lost'])} (included in realized P&L)",
                          f"Capped {money(saved['capped'])} | vendor exit {money(saved['liquidation'])}",
                          f"Equity {money(saved['equity'])} | unrealized {money(saved['unrealized'])}"
                          f" | open capital age {saved['age']}h | sold capital held {saved['holding']}h"
                          .replace("Noneh", "n/a")])
            lines.extend(performance_lines(saved.get("performance"),scenario in tr.ADAPTIVE))
            if scenario in (tr.V3,tr.CRATES):
                lines.append(f"Independent start {stamp(saved['start'])} UTC | {saved['runs']} runs")
                for w in saved["exits"]:
                    lines.append(f"{w['hours']}h full exits {w['sold']}/{w['total']} mature lots")
            for axis, buckets in saved.get("cohorts",{}).items():
                for label,b in sorted(buckets.items()):
                    lines.append(f"Purchase {axis} {label} (Berlin) | {b['lots']} lots | realized {money(b['realized'])}"
                                 f" | lost deposits {money(b['lost'])} | open cost {money(b['cost'])} | capped P&L {money(b['capped'])}")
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

        lines.append("Comparison equity in copper, UTC | Adaptive | Conservative | Optimistic | Adaptive V2 | Adaptive V3 | Waylaid Crates")
        points = {}
        for row in trial["history"]:
            points.setdefault(row["stamp"], {})[row["scenario"]] = row["equity"]
        for t, values in sorted(points.items()):
            lines.append(stamp(t)+" | "+" | ".join(str(values[s]) if values.get(s) is not None else "-" for s in tr.TRIAL))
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


def performance_lines(stats, adaptive):
    if not stats:
        return []
    rate = stats["copperPerGoldHour"]
    unit = f"{rate}c" if rate is not None else "n/a"
    slow = " / ".join(tr.money(x) for x in stats["slow"])
    lines = [f"Realized per gold-hour {unit} | purchase exposure {stats['capitalHours']} gold-hours",
             f"Open cost ≥24/48/72h {slow} | zero fills ≥24h {tr.money(stats['unsold'])}"]
    for lot in stats["stalled"]:
        state = "no fills" if lot["untouched"] else "partial"
        lines.append(f"Slow #{lot['item']} | {lot['age']}h | {state} | tied {tr.money(lot['cost'])}")
    if adaptive:
        lines.append(f"Forecasts 30d | past ETA {stats['overdue']} open lots | tied {tr.money(stats['overdueCapital'])}")
        if stats["closed"]:
            lines.append(f"Closed with forecast {stats['closed']} | mean ETA {stats['forecastHours']}h"
                         f" | mean simulated exit {stats['actualHours']}h | mean absolute error {stats['errorHours']}h")
        for d in stats["latest"]:
            lines.append(f"Overdue #{d['item']} by {d['hours']}h | tied {tr.money(d['capital'])}")
    return lines


def studies(path, now):
    """Only numeric summaries of automatic studies, never manual queries or raw payloads."""
    journal = path.with_name(path.name+".replays.sqlite3")
    if not journal.is_file():
        return []
    try:
        with closing(sqlite3.connect(journal.resolve().as_uri()+"?mode=ro",uri=True,timeout=.25)) as db:
            if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='studies'").fetchone():
                return []
            rows = db.execute("""SELECT stamp,summary FROM studies WHERE stamp BETWEEN ? AND ?
                ORDER BY stamp DESC LIMIT 24""",(now-24*g.HOUR,now)).fetchall()
        lines = []
        for source,blob in rows:
            d = history.unpack(blob)
            values = []
            for key in tr.TRIAL:
                if key not in d["accounts"]:
                    values.append("n/a")
                    continue
                a = d["accounts"][key]
                price = "n/a" if a["capped"] is None else tr.money(int(a["capped"]))
                values.append(f"{price} ({int(a['lots'])} lots)")
            lines.append(f"API replay #{int(d['item'])} | overview {stamp(source)} | end {stamp(int(d['end']))}"
                         f" | {int(d['count'])} snapshots | {int(d['missing'])} gaps | " + " / ".join(values))
        return (["Automatic item studies · reconstructed ≤7d · 0c deposit · capped from 100g"
                 " · Adaptive / Conservative / Optimistic / Adaptive V2 / Adaptive V3 / Waylaid Crates"]+lines) if lines else []
    except (sqlite3.Error, ValueError, TypeError, KeyError, OverflowError, OSError, zlib.error):
        return ["Automatic item studies unavailable"]
