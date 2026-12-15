"""One consistent, read-only snapshot of both saved simulation portfolios."""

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
            "Simulated P&L excludes unsold stock. Last ask is not a guaranteed sale price.",
            "Conservative: up to 10% of estimated hourly sales. Optimistic: full fill at target.",
        ])
        for scenario in tr.SCENARIOS:
            saved = summary["accounts"][scenario]
            lines.extend(["", f"[{scenario.title()}]",
                          f"Cash {tr.money(saved['cash'])} | available {tr.money(max(0, saved['cash']-rules.reserve))}"
                          f" | invested {tr.money(saved['tied'])} | realized {tr.money(saved['realized'])}"
                          f" | review {saved['review']}"])
            lots = db.execute("""
                SELECT p.item,i.name,p.opened,p.quantity,p.remaining,p.cost_each,p.target,
                       q.ask_copper,p.proceeds
                FROM paper_positions p JOIN items i ON i.id=p.item
                LEFT JOIN quotes q ON q.item_id=p.item AND q.snapshot_id=(
                    SELECT id FROM snapshots WHERE market=? ORDER BY source_ms DESC LIMIT 1)
                WHERE p.market=? AND p.scenario=?
                ORDER BY p.remaining>0 DESC,p.opened DESC,p.item
            """, (g.MARKET, g.MARKET, scenario))
            lines.append("Item | opened | bought/sold/left | buy/target/last ask (copper each) | net proceeds/P&L (copper) | state")
            bought = sold = count = 0
            for key, name, opened, qty, left, cost, target, ask, proceeds in lots:
                count += 1
                bought += qty
                sold += qty-left
                action = "CLOSED" if not left else "REVIEW" if now-opened >= tr.HORIZON else "HOLD"
                profit = proceeds - (qty-left)*cost
                lines.append(f"{item_name(name)} #{key} | {stamp(opened)} | {qty}/{qty-left}/{left}"
                             f" | {cost}/{target}/{ask or '-'} | {proceeds}/{profit} | {action}")
            lines.append(f"{count} lots | units bought {bought}, sold {sold}, left {bought-sold}")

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
