"""One consistent, read-only snapshot of all saved simulation portfolios."""

import sqlite3
from contextlib import closing

import goblinquant as g
import trading as tr


def stamp(ms):
    return g.utc(ms)[:16].replace("T", " ") if ms is not None else "none"


def item_name(value):
    return " ".join((value or "Unknown").split()).replace("|", "/")[:100]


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
            gaps = state["gaps"]
            lines.append(f"Estimated missing hours between imports: {sum(x['missing'] for x in gaps)}")
            for gap in gaps[-10:]:
                lines.append(f"Gap {gap['after_utc'][:16]} to {gap['before_utc'][:16]}: {gap['missing']}h")
            if len(gaps) > 10:
                lines.append("Only the last 10 gaps are listed.")
        lines.extend([
            f"Per portfolio: start {tr.money(rules.capital)}, reserve {tr.money(rules.reserve)}, "
            f"max/item {tr.money(rules.item_limit)}, fee {rules.fee}%, no lost deposits.",
            "Realized P&L excludes unsold stock. Last ask is not a guaranteed sale price.",
            "Conservative: up to 10% of estimated hourly sales. Optimistic: full fill at target.",
        ])
        trial = summary["trial"]
        lines.extend(["", f"Trial from {stamp(trial['start'])} UTC | {trial['hours']}/168h covered"
                      f" | {trial['missing']} missing hours | paper only",
                      "Equity = cash + latest asks net of fees. Missing prices = n/a.",
                      "Adaptive: 5g risk cap, 10g otherwise. Partial fills. Exit after 72h subject to volume."])
        if trial["milestone"]:
            lines.append(f"First checkpoint {stamp(trial['milestone'])} UTC | equity in copper {trial['checkpoint']}")
        def money(value):
            return tr.money(value) if value is not None else "n/a"
        for scenario, saved in {**trial["accounts"], **summary["accounts"]}.items():
            lines.extend(["", f"[{scenario.title()}]",
                          f"Cash {tr.money(saved['cash'])} | available {tr.money(max(0, saved['cash']-rules.reserve))}"
                          f" | invested {tr.money(saved['tied'])} | realized {tr.money(saved['realized'])}"
                          f" | review {saved['review']}",
                          f"Equity {money(saved['equity'])} | unrealized {money(saved['unrealized'])}"
                          f" | open capital age {saved['age']}h | sold capital held {saved['holding']}h"
                          .replace("Noneh", "n/a")])
            lines.append("Item | opened | bought/sold/left | buy/target/last ask (copper each) | net proceeds/realized (copper) | state | unrealized (copper)")
            for d in saved["lots"]:
                qty, left = d["quantity"], d["remaining"]
                lines.append(f"{item_name(d['name'])} #{d['item']} | {stamp(d['opened'])} | {qty}/{qty-left}/{left}"
                             f" | {d['price']}/{d['target']}/{d['ask'] or '-'} | {d['proceeds']}/{d['realized']}"
                             f" | {d['action']} | {d['unrealized'] if d['unrealized'] is not None else 'n/a'}")
            bought, sold = saved["bought"], saved["sold"]
            rate = f"{100*sold/bought:.1f}%" if bought else "n/a"
            lines.append(f"{len(saved['lots'])} lots | units bought {bought}, sold {sold}, left {bought-sold} | sell-through {rate}")

        lines.append("Trial equity in copper, UTC | Adaptive | Conservative | Optimistic")
        points = {}
        for row in trial["history"]:
            points.setdefault(row["stamp"], {})[row["scenario"]] = row["equity"]
        for t, values in sorted(points.items()):
            lines.append(stamp(t)+" | "+" | ".join(str(values[s]) if values[s] is not None else "-" for s in tr.TRIAL))
        lines.extend(["", "Automatic history, latest 168 runs per portfolio, UTC",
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
