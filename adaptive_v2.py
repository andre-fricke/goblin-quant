"""Experimental paper-only sizing, based on previously observed baseline outcomes."""
from statistics import median_low

from history import DAY, HOUR, unpack


def calibration(db, market, stamp, known):
    """Use only the first 24 hours of each fully observed baseline cohort."""
    ratios = []
    for opened, body in db.execute("""SELECT stamp,payload FROM decisions
            WHERE strategy='adaptive' AND stamp BETWEEN ? AND ? AND decided<=?
            AND stamp IN (SELECT opened FROM paper_positions WHERE market=? AND scenario='adaptive')
            ORDER BY stamp DESC LIMIT 96""", (stamp-30*DAY, stamp-DAY-1, known, market)):
        for lot in unpack(body)["buys"]:
            eta = lot.get("etaHours")
            if not eta or eta > 12:
                continue
            sold, last = db.execute("""SELECT sum(capital),max(stamp) FROM paper_fills
                WHERE market=? AND scenario='adaptive' AND item=? AND opened=? AND stamp<=?""",
                (market,lot["item"],opened,opened+DAY)).fetchone()
            # Censor open and partial lots at 24 hours, without using later outcomes.
            elapsed = last-opened if (sold or 0)>=lot["cost"] else DAY
            ratios.append(min(300,max(100,elapsed*100//(eta*HOUR))))
    n = len(ratios)
    # Eight neutral observations shrink the median correction towards baseline.
    factor = 100 if n<8 else 100+(median_low(ratios)-100)*n//(n+8)
    return dict(etaFactorPct=factor, calibrationLots=n)


def size(limits, model, reference=None):
    """Copy the baseline limits so V2 can never change the control strategy."""
    regimes = limits["calendar"]
    event = regimes.get("event")
    normal = limits["medians"].get("7")
    # Event timing alone is not proof of an effect. Limit risk with sparse evidence.
    event_risk = event is not None and (
        not normal or not event["median"] or abs(event["median"]-normal)*100 >= 20*normal
        or limits["contextRisk"])
    # A short price surge may unwind even without an event calendar.
    surge = bool(reference and normal and reference*100 >= 130*normal)
    cap = limits["cap"]
    if limits["rateMilli"]:
        cap = min(cap, max(1, limits["rateMilli"]*24*100//(1000*model["etaFactorPct"])))
    if event_risk or surge:
        cap = max(1,cap//2)
    return dict(limits, **model, eventRisk=event_risk or surge, surge=surge, cap=cap)
