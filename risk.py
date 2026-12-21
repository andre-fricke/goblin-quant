"""Experimental listing risk and descriptive purchase cohorts."""
from collections import defaultdict
from datetime import datetime
from zoneinfo import ZoneInfo
import history

HERBS = {"purple lotus", "liferoot", "fadeleaf", "kingsblood", "grave moss", "goldthorn",
         "peacebloom", "silverleaf", "briarthorn", "earthroot", "swiftthistle", "wild steelbloom",
         "bruiseweed", "mageroyal", "stranglekelp", "khadgar's whisker", "firebloom", "sungrass",
         "blindweed", "ghost mushroom", "gromsblood", "dreamfoil", "mountain silversage",
         "plaguebloom", "icecap", "black lotus", "golden sansam", "arthas' tears"}


def group(name):
    key = (name or "").strip().casefold()
    if key.startswith("waylaid crate:"):
        return "Waylaid Crates"
    if key in HERBS:
        return "Herbs"
    if any(w in key for w in ("potion", "elixir", "flask of", "draught of")):
        return "Alchemy"
    if key in {"gingerbread cookie", "preserved holly", "eggnog", "snowball"}:
        return "Winter"
    if key.endswith((" ore", " bar", " stone")):
        return "Mining"
    if key.endswith(("cloth", " leather", " hide")):
        return "Textiles and hides"
    return "Other"


def capacity(db, item, target, stamp, known):
    """Prior non-overlapping listing windows, excluding posting and renewal slots."""
    hour = history.HOUR
    high = dict(db.execute("SELECT t,hi FROM hourly_detail WHERE item=? AND t BETWEEN ? AND ? AND learned<=?",
                           (item, stamp-30*history.DAY, stamp-1, known)))
    days = defaultdict(list)
    for t, ask, sold, sure, _ in history.points(db,item,stamp-1,721,known):
        age = stamp//hour - t//hour
        if not 0 < age < 720 or age%24 == 0 or sold is None:
            continue
        if sure is not None:
            sold = (sold+min(sold,sure))//2
        ok = ask and ask>=target and (high.get(t) is None or high[t]>=target)
        days[age//24].append(sold//10 if ok else 0)
    return [sum(slots) for slots in days.values() if len(slots)>=12]


def estimate(deal, windows, loss):
    # One extra no-sale window. Unsold inventory stays at cost, with no book gain.
    qty = deal["quantity"]
    left = [max(0,qty-flow) for flow in windows]+[qty]
    n = len(left)
    margin = deal["profit"]//qty
    losses = sum(loss(x) for x in left)
    expected = ((qty*n-sum(left))*margin-losses)//n
    return dict(expectedNet=expected, expectedLoss=(losses+n-1)//n,
                fullExitPct=100*left.count(0)//n, windows=n-1, group=group(deal["name"]))


def cohorts(lots):
    result = {"group":{}, "weekday":{}, "hour":{}}
    zone = ZoneInfo("Europe/Berlin")
    for lot in lots:
        local = datetime.fromtimestamp(lot["opened"]//1000,zone)
        start = local.hour//6*6
        keys = (group(lot["name"]), "Mon Tue Wed Thu Fri Sat Sun".split()[local.weekday()],
                f"{start:02}–{start+6:02}")
        for buckets, key in zip(result.values(),keys):
            b = buckets.setdefault(key,dict(lots=0,realized=0,lost=0,cost=0,capped=0))
            b["lots"] += 1
            for field in ("realized","lost","cost"):
                b[field] += lot[field]
            if lot["remaining"] and lot["cappedNet"] is None:
                b["capped"] = None
            if b["capped"] is not None:
                b["capped"] += lot["realized"]+lot["remaining"]*(lot["cappedNet"] or 0)-lot["cost"]
    return result
