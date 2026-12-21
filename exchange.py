"""Local Forever watchlist, numeric scan import and private report sync."""
import base64
from contextlib import closing
import hashlib
import io
import json
from pathlib import Path
import re
import sqlite3
import tempfile
import time
from urllib.error import HTTPError
from urllib.request import build_opener, HTTPRedirectHandler, Request
import zipfile

import bridge
import goblinquant as g
import paper_report
import archive_sweep
import visit_search
import visit_audit
import validation

REPO = "andre-fricke/goblin-quant-data"
REPO_ID = 1498128339
SIM, AH = "simulation.txt", "auction-house.json"
HEADER = "source checked modeGold budget reservePct itemPct riskPct minROI feePct count".split()
FIELDS = "item observed snapshot live target quantity cost estimatedProfit hours state".split()
STATES = "unused excluded timeout incomplete unavailable liveOnly allocated filtered".split()


class Blocked(Exception):
    pass


def atomic(path, data):
    if path.is_symlink():
        raise Blocked("Unexpected symlink")
    if path.exists() and path.read_bytes() == data:
        return
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as out:
        tmp = Path(out.name)
        try:
            out.write(data)
            out.close()
            tmp.replace(path)
        finally:
            tmp.unlink(missing_ok=True)


def folder(root):
    root = Path(root)
    if root.name != "_forever_":
        root /= "_forever_"
    addons = root/"Interface/AddOns"
    if root.resolve() != root.absolute() or addons.resolve() != addons or not addons.is_dir():
        raise Blocked("Choose the original _forever_ folder with Interface/AddOns")
    target = addons/"GoblinQuant"
    if target.is_symlink():
        raise Blocked("Unexpected addon symlink")
    return target


def install(target):
    target.mkdir(exist_ok=True)
    toc = target/"GoblinQuant.toc"
    if any(target.iterdir()) and (toc.is_symlink() or not toc.is_file()
            or b"## Title: GoblinQuant\n" not in toc.read_bytes()):
        raise Blocked("Unknown addon folder")
    with zipfile.ZipFile(io.BytesIO(bridge.archive())) as z:
        for name in reversed(z.namelist()):
            path = target/Path(name).name
            if path.name == "References.lua" and path.exists():
                if path.is_symlink() or not path.read_bytes().startswith(b"-- GoblinQuant watchlist\n"):
                    raise Blocked("Unknown references file")
                continue
            atomic(path, z.read(name))


def references(db, target, stamp, selected="general"):
    plan = bridge.checks(db, stamp, selected)
    code = plan["batch"]
    if not code:
        state = "pending" if plan.get("pending") else "emptyV3" if selected==bridge.tr.V3 else "empty"
        data = (f'-- GoblinQuant watchlist\nlocal _,G=...\nG.referenceStamp={plan["stamp"]//1000}\n'
                f'G.referenceState="{state}"\n')
        atomic(target/"References.lua", data.encode("ascii"))
        return False
    if not re.fullmatch(r"GQ[34]:eu-2-113:[0-9:,]+", code):
        raise Blocked("Invalid watchlist")
    data = ('-- GoblinQuant watchlist\nlocal _,G=...\n'
            f'G.referenceStamp={plan["stamp"]//1000}\nG.referenceCode="{code}"\n')
    atomic(target/"References.lua", data.encode("ascii"))
    return True


def parse_scan(line):
    parts = line.split(",")
    linked = line.startswith("AH2:")
    prefix = ("AH2:" if linked else "AH1:")+g.MARKET+":"
    if not line.startswith(prefix) or not re.fullmatch(r"[0-9:,]+", line[len(prefix):]):
        raise ValueError
    values = list(map(int, parts[0][len(prefix):].split(":")))
    extra = {}
    if linked:
        seq, build, expires, started = values[10:]
        values = values[:10]
        if not (0 < seq <= 2**53 and 0 <= build < 10**9 and
                values[0] <= started <= values[1] and 0 < expires <= values[0]+5400):
            raise ValueError
        extra = dict(decision=seq,build=build,expires=expires,started=started)
    source, checked, mode, budget, reserve, limit, risk, roi, fee, count = values
    if not (0 < source <= checked <= time.time()+300 and mode in (0,10,50,100,500)
            and (not mode or budget == mode*10000) and budget <= 2**53
            and reserve <= 100 and risk <= limit <= 100 and roi <= 999 and fee <= 100
            and 1 <= count == len(parts)-1 <= 24):
        raise ValueError
    rows, seen = [], set()
    for part in parts[1:]:
        numbers = list(map(int, part.split(":")))
        top = numbers.pop() if linked else 0
        if top > 5000000:
            raise ValueError
        item, observed, ask, live, target, qty, cost, profit, hours, state = numbers
        if not (0 < item <= 2147483647 and item not in seen and 1 <= state < len(STATES)
                and (not observed or source <= observed <= checked) and max(numbers) <= 2**53
                and ask <= 5000000 and target <= 10000000 and qty <= 100000 and cost <= budget
                and (checked-source < 5400 or not any((ask,target,qty,cost,profit,hours)))
                and (state == 6) == bool(qty) and (not qty or live and cost >= live*qty)
                and profit+cost == qty*(target*(100-fee)//100)):
            raise ValueError
        seen.add(item)
        rows.append(dict(zip(FIELDS,numbers),state=STATES[state],roiPct=profit*100//cost if cost else None))
        if linked:
            rows[-1]["highest"] = top
    if sum(r["cost"] for r in rows) > budget-budget*reserve//100:
        raise ValueError
    return dict(zip(HEADER, values), items=rows,**extra)


def scans(root):
    paths = list(root.glob("WTF/Account/*/SavedVariables/GoblinQuant.lua"))
    if len(paths)>1:
        raise Blocked("Multiple accounts · AH export paused")
    if not paths:
        return []
    path = paths[0]
    if path.resolve()!=path or not path.is_file() or path.stat().st_size>256000:
        raise Blocked("Unexpected scan file")
    raw = path.read_text(encoding="utf-8-sig")
    if "GoblinQuantScans" not in raw:
        return []
    groups = re.findall(r"(?m)^\s*GoblinQuantScans\s*=\s*\{([^{}]*)\}", raw)
    if len(groups)!=1:
        raise ValueError
    result = {}
    for entry in groups[0].splitlines():
        if not entry.strip():
            continue
        match = re.fullmatch(r'\s*(?:\[\d+\]\s*=\s*)?"([^"]{1,8192})"\s*,?\s*(?:--\s*\[\d+\])?\s*',entry)
        if not match:
            raise ValueError
        line = match[1]
        scan = parse_scan(line)
        key = (scan["decision"],scan["source"],scan["started"],scan["checked"]) if "decision" in scan else line
        result[key] = scan
    if len(result)>30:
        raise ValueError
    return sorted(result.values(),key=lambda x:x["checked"])


def reconcile(db, scan):
    """Classify each original purchase once, never infer an order from a missing row."""
    if "decision" not in scan:
        return
    row = db.execute("SELECT stamp FROM decisions WHERE seq=? AND strategy=?",
                     (scan["decision"],bridge.tr.V3)).fetchone()
    if not row or row[0]//1000 != scan["source"]:
        scan["unverified"] = "unknown decision"
        return
    plan = bridge.decision_plan(db,row[0],scan["decision"])
    if not plan:
        scan["unverified"] = "missing decision"
        return
    observed = {r["item"]:r for r in scan["items"]}
    counts = dict(full=0,partial=0,unavailable=0,unchecked=0)
    totals = sum(d["quantity"]*d["price"]+d["deposit"] for d in plan["deals"])
    for index,d in enumerate(plan["deals"]):
        r = observed.get(d["item"])
        status,reason = "unchecked",None
        if index>=24:
            reason = "list limit"
        elif scan["checked"]>=scan["expires"]:
            reason = "expired"
        elif scan["started"]<plan["decided"]//1000 or totals>plan["paperAvailable"]:
            reason = "invalid decision time or budget"
        elif not r:
            reason = "missing row"
        elif r["state"] in ("timeout","incomplete","excluded","liveOnly"):
            reason = r["state"]
        elif (not scan["started"]<=r["observed"]<=scan["checked"] or
              (r["snapshot"],r["target"])!=(d["ask"],d["target"])):
            reason = "missing or mismatched evidence"
        elif not r["quantity"]:
            status = "unavailable"
            reason = "above limit" if r["live"]>d["price"] else r["state"]
        elif (r["quantity"]>d["quantity"] or not r["live"]<=r["highest"]<=d["price"]
              or r["cost"]>r["quantity"]*r["highest"]
              or r["cost"]>scan["budget"]*scan["riskPct" if d["risk"] else "itemPct"]//100
              or r["estimatedProfit"]*100<scan["minROI"]*r["cost"]):
            reason = "inconsistent allocation"
        else:
            status = "full" if r["quantity"]==d["quantity"] else "partial"
        d.update(result=status,reason=reason,matched=None if status=="unchecked" else r["quantity"])
        counts[status]+=1
    mode = f'Virtual {scan["modeGold"]}g' if scan["modeGold"] else "Character budget"
    scan["comparison"] = dict(plan,counts=counts,mode=mode)


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def api(token, suffix="", payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    request = Request("https://api.github.com/repos/"+REPO+suffix, data=data,
                      method="PUT" if data else "GET",
                      headers={"Authorization":"Bearer "+token, "Content-Type":"application/json",
                               "User-Agent":"GoblinQuant/"+g.VERSION})
    try:
        with build_opener(NoRedirect()).open(request,timeout=12) as response:
            return json.load(response)
    except HTTPError as exc:
        if exc.code==404 and suffix and not data:
            return None
        raise Blocked(f"GitHub HTTP {exc.code} · check token and access") from None


def upload(token, name, data):
    if name not in (SIM,AH) or len(data)>950000:
        raise Blocked("Unexpected report size or name")
    path = "/contents/"+name
    old = api(token,path)
    payload = dict(message="Update "+name,content=base64.b64encode(data).decode())
    if old:
        if old.get("type")!="file" or old.get("encoding")!="base64":
            raise Blocked("Unexpected remote file")
        if base64.b64decode(old["content"])==data:
            return
        payload["sha"]=old["sha"]
    meta = api(token)
    if (meta.get("private") is not True or meta.get("visibility")!="private"
            or meta.get("id")!=REPO_ID or meta.get("full_name")!=REPO):
        raise Blocked("Upload blocked · check private repository")
    api(token,path,payload)


class Exchange:
    def __init__(self):
        self.sent = {}
        self.installed = self.stamp = None
        self.simulation = None
        self.retry = 0
        self.status = "Waiting"

    def run(self, db, root, secret):
        reports = {}
        local = "Off"
        with closing(sqlite3.connect(db.resolve().as_uri()+"?mode=ro",uri=True)) as conn:
            stamp = conn.execute("SELECT max(source_ms) FROM snapshots WHERE market=?", (g.MARKET,)).fetchone()[0]
            selected = bridge.source(conn)
            checkpoint = conn.execute("SELECT max(seq) FROM decisions").fetchone()[0]
            failure = conn.execute("""SELECT max(attempted) FROM history_queue
                WHERE status NOT IN ('ok','fetching','pending')""").fetchone()[0]
        if root:
            try:
                target = folder(root)
                if self.installed != target:
                    install(target)
                    self.installed = target
                    self.stamp = None
                key = (stamp,selected,checkpoint if selected==bridge.tr.V3 else None)
                if stamp and self.stamp != key:
                    self.ready = references(db,target,stamp,selected)
                    self.stamp = key
                local = "Watchlist ready" if stamp and self.ready else "Waiting for items"
                history = scans(target.parents[2])
                local += f" · {len(history)} scans"
                if history:
                    ids = {x["item"] for scan in history for x in scan["items"]}
                    with closing(sqlite3.connect(db.resolve().as_uri()+"?mode=ro",uri=True)) as conn:
                        names = dict(conn.execute("SELECT id,name FROM items WHERE id IN ("+
                                                  ",".join("?"*len(ids))+")",tuple(ids)))
                    with closing(sqlite3.connect(db)) as conn, conn:
                        for scan in history:
                            reconcile(conn,scan)
                        latest = next((s for s in reversed(history) if "comparison" in s),None)
                        if latest:
                            value = json.dumps(dict(checked=latest["checked"],build=latest["build"],
                                                    **latest["comparison"]))
                            conn.execute("""INSERT INTO ah_checks(market,latest) VALUES(?,?)
                                ON CONFLICT(market) DO UPDATE SET latest=excluded.latest
                                WHERE latest IS NOT excluded.latest""",(g.MARKET,value))
                    for scan in history:
                        for x in scan["items"]:
                            x["name"] = names.get(x["item"])
                            x["liveDeltaPct"] = (round(100*(x["live"]/x["snapshot"]-1),2)
                                                if x["snapshot"] and x["live"] else None)
                    reports[AH] = json.dumps(dict(market=g.MARKET, schema=1, currency="copper",
                        time="unix seconds", readOnly=True, scans=history),indent=1).encode()
            except Blocked as exc:
                local = str(exc)
            except Exception:
                local = "Check folder or scan format"
        if not secret:
            return local, "Off"
        if time.monotonic()<self.retry:
            return local, self.status
        try:
            if stamp:
                # A study or a failed fetch can arrive after this snapshot was exported.
                journal = db.with_name(db.name+".replays.sqlite3")
                try:
                    revision = journal.stat().st_mtime_ns
                except OSError:
                    revision = None
                sweep = archive_sweep.progress(db,stamp,latest=True)
                # Publish completion once without generating one upload per item.
                complete = bool(sweep and sweep["done"]>=sweep["eligible"])
                portfolio = archive_sweep.portfolio_result(db,stamp)
                search = visit_search.latest(db,stamp)
                stage = search and (search["end"],sum(search["done"]>=n for n in (24,300,2324)))
                audit = visit_audit.latest(db,stamp)
                milestone = audit and (audit["frozen"],(audit["forward"] or {}).get("hours"))
                weekly = validation.latest(db,stamp)
                key = (stamp,weekly and weekly["hours"],stage,milestone,checkpoint,failure,revision,complete,portfolio and portfolio["end"],
                       bool(portfolio and portfolio.get("schedules")))
                if not self.simulation or self.simulation[0]!=key:
                    body = ("As of market snapshot (not current time)\n"+paper_report.render(db,stamp)).encode()
                    self.simulation = (key,body) if b"Automatic item studies unavailable" not in body else None
                    reports[SIM] = body
                else:
                    reports[SIM] = self.simulation[1]
            for name,data in reports.items():
                digest = hashlib.sha256(data).digest()
                if digest!=self.sent.get(name):
                    atomic(db.parent/name,data)
                    upload(secret(),name,data)
                    self.sent[name]=digest
            self.status = "Synced · "+str(len(reports))+" reports" if reports else "Waiting for data"
        except Exception as exc:
            self.status = str(exc) if isinstance(exc,Blocked) else "Sync failed · retrying"
            self.retry = time.monotonic()+120
        return local,self.status
