"""Forever EU PvP Horde. Immutable detail observations and bounded, serial backfill."""
import json
from urllib.error import HTTPError
import zlib

HOUR = 3600000
DAY = HOUR*24
MARKET = 'eu-2-113'
HOURLY = 'ask ask2 listed listings depth5 median sold value hi lo added cancelled expired sure'.split()
DAILY = 'd open high low close vol value listed hours sure'.split()
QUOTA = 12


def setup(db):
    db.executescript("""
        CREATE TABLE IF NOT EXISTS calendars(learned INTEGER PRIMARY KEY,payload BLOB NOT NULL);
        CREATE TABLE IF NOT EXISTS late_signals(snapshot INTEGER PRIMARY KEY,learned INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS overview_data(
            snapshot INTEGER PRIMARY KEY REFERENCES snapshots, extras BLOB NOT NULL);
        CREATE TABLE IF NOT EXISTS hourly_seed(
            item INTEGER, slot INTEGER, learned INTEGER, ask INTEGER, sold INTEGER,
            PRIMARY KEY(item,slot)) WITHOUT ROWID;
        CREATE TABLE IF NOT EXISTS hourly_detail(
            item INTEGER, t INTEGER, learned INTEGER,
            ask INTEGER, ask2 INTEGER, listed INTEGER, listings INTEGER, depth5 INTEGER,
            median INTEGER, sold INTEGER, value INTEGER, hi INTEGER, lo INTEGER,
            added INTEGER, cancelled INTEGER, expired INTEGER, sure INTEGER,
            PRIMARY KEY(item,t)) WITHOUT ROWID;
        CREATE TABLE IF NOT EXISTS candles(
            item INTEGER, day INTEGER, learned INTEGER, data TEXT NOT NULL,
            PRIMARY KEY(item,day,learned)) WITHOUT ROWID;
        CREATE TABLE IF NOT EXISTS detail_fetch(
            item INTEGER, stamp INTEGER, learned INTEGER, hours INTEGER, extra BLOB NOT NULL,
            PRIMARY KEY(item,stamp)) WITHOUT ROWID;
        CREATE TABLE IF NOT EXISTS history_queue(
            stamp INTEGER, item INTEGER, priority INTEGER, attempted INTEGER, status TEXT,
            PRIMARY KEY(stamp,item)) WITHOUT ROWID;
        CREATE INDEX IF NOT EXISTS history_attempt ON history_queue(attempted);
        CREATE TABLE IF NOT EXISTS history_control(id INTEGER PRIMARY KEY, resume INTEGER);
    """)


def pack(data):
    return zlib.compress(json.dumps(data,separators=(',',':'),sort_keys=True).encode(), 3)


def unpack(blob):
    return json.loads(zlib.decompress(blob))


def archive_overview(db, key, data, learned):
    """s/v are relative slots, not exact historic Blizzard timestamps."""
    stamp = data['t']
    slot = stamp//HOUR
    occupied = {t//HOUR for t, in db.execute(
        'SELECT source_ms FROM snapshots WHERE market=? AND source_ms BETWEEN ? AND ?',
        (MARKET,(slot-23)*HOUR,stamp))}
    missing = [i for i in range(23) if slot-23+i not in occupied]
    extras = {'house':data['house'], 'hours':data.get('hours'), 'f':[], 'rows':[]}
    base = set('ask ask2 listed listings depth5 median vol24'.split())
    indexes = [i for i,k in enumerate(data['f']) if k not in base]
    extras['f'] = [data['f'][i] for i in indexes]
    ask = data['f'].index('ask')
    seeds = []
    for it in data['items']:
        item = it['id']
        extras['rows'].append([item, [it['o'][i] for i in indexes], it.get('sell'), it.get('buy'),
                               int(bool(it.get('nc')))])
        s,v = it.get('s'),it.get('v')
        if not isinstance(s,list) or len(s)!=24 or s[-1]!=it['o'][ask]:
            continue
        if not isinstance(v,list) or len(v)!=24:
            v = [None]*24
        for i in missing:
            p = s[i] if type(s[i]) is int and 0<s[i]<2**63 else None
            n = v[i] if type(v[i]) is int and 0<=v[i]<2**63 else None
            if p is not None or n is not None:
                seeds.append((item,slot-23+i,learned,p,n))
        if it.get('nc') and (s[-1] or v[-1] is not None) and type(v[-1]) is int and 0<=v[-1]<2**63:
            seeds.append((item,slot,learned,s[-1],v[-1]))
    db.executemany("INSERT OR IGNORE INTO hourly_seed VALUES(?,?,?,?,?)",seeds)
    db.execute("INSERT INTO overview_data VALUES(?,?)",(key,pack(extras)))


class HistoryError(ValueError):
    """Safe, locally generated validation message."""


def number(n):
    if type(n) is not int or not 0<=n<2**63:
        raise HistoryError('Invalid numeric history value')
    return n


def store(db, item, data, learned, hours):
    h = data['house']
    if (h['key'],h['region'],h['house'],h['grp'],h['faction'],h['ruleset'],data['item']['id']) != (
            MARKET,'eu',113,1,'horde',2,item):
        raise HistoryError('Wrong history market or item')
    stamp = number(h['snapshot'])
    if stamp>learned+300000 or stamp<10**12 or not 1<=hours<=720:
        raise HistoryError('Invalid history time')
    series = data['series']
    times = series['t']
    if (len(times)>730 or times!=sorted(set(times)) or len(set(data['f']))!=len(data['f'])
            or not set(HOURLY[:-1])<=set(data['f'])
            or any(len(series[k])!=len(times) for k in data['f'])):
        raise HistoryError('Invalid hourly schema')
    rows = []
    for i,t in enumerate(times):
        if not stamp-721*HOUR<=number(t)<=stamp:
            raise HistoryError('History outside requested period')
        if t < stamp-(hours+1)*HOUR:
            continue  # Some responses include an older prefix.
        values = [series[k][i] if k in data['f'] else None for k in HOURLY]
        for field,n in zip(HOURLY,values):
            if n is not None:
                try:
                    number(n)
                except HistoryError:
                    raise HistoryError(f'Invalid {field} at {t}') from None
        ask,second,listed,listings,depth,median,sold,*_,sure = values
        # Empty market hours are observations, never zero-priced offers.
        empty = ask is None and second is None and listed == listings == 0 and not depth
        if not empty and (not ask or not listed or not listings or listings>listed):
            raise HistoryError(f'Inconsistent stock at {t}')
        if (depth or 0)>listed:
            raise HistoryError(f'Inconsistent depth at {t}')
        if second is not None and second<=ask:
            raise HistoryError(f'Inconsistent price levels at {t}')
        if sure is not None and (sold is None or sure>sold):
            raise HistoryError(f'Inconsistent sales split at {t}')
        rows.append((item,t,learned,*values))
    if times and not rows:
        raise HistoryError('History outside requested period')
    daily = data.get('daily') or {'f':[], 'rows':[]}
    candles = []
    for row in daily['rows']:
        if len(row)!=len(daily['f']) or len(set(daily['f']))!=len(row):
            raise HistoryError('Invalid daily schema')
        fields = dict(zip(daily['f'],row))
        day = number(fields['d'])
        if day%DAY or day>stamp or not fields['close']:
            raise HistoryError('Invalid daily time or close')
        for k in DAILY:
            if fields.get(k) is not None:
                number(fields[k])
        candles.append((day,json.dumps([fields.get(k) for k in DAILY[1:]],separators=(',',':'))))
    extra = {k:data.get(k) for k in ('book','bookT','bookMore','method','trades','item','house')}
    for name,length,limit in [('book',3,60),('trades',4,200)]:
        group = extra[name] or []
        if len(group)>limit or any(len(r)!=length for r in group):
            raise HistoryError('Invalid depth or trades')
        for r in group:
            for n in r:
                if n is not None:
                    number(n)
    if len(set(d for d,_ in candles))!=len(candles):
        raise HistoryError('Duplicate daily candle')
    with db:
        if rows:
            existing = {r[1]:r[3:] for r in db.execute(
                "SELECT * FROM hourly_detail WHERE item=? AND t BETWEEN ? AND ?",
                (item,rows[0][1],rows[-1][1]))}
            if any(r[1] in existing and r[3:]!=existing[r[1]] for r in rows):
                raise HistoryError("Conflicting hourly revision")
        db.executemany('INSERT OR IGNORE INTO hourly_detail VALUES('+','.join('?'*17)+')', rows)
        for day,body in candles:
            prev = db.execute('SELECT data FROM candles WHERE item=? AND day=? ORDER BY learned DESC LIMIT 1',
                              (item,day)).fetchone()
            if prev != (body,):
                db.execute('INSERT INTO candles VALUES(?,?,?,?)',(item,day,learned,body))
        db.execute('INSERT OR IGNORE INTO detail_fetch VALUES(?,?,?,?,?)',
                   (item,stamp,learned,hours,pack(extra)))
    return len(rows)


def points(db,item,end,hours,known):
    """One observation per UTC hour. Prefer exact local asks over backfilled slots."""
    first = end//HOUR-hours+1
    slots = {slot:(slot*HOUR,p,v,None,'overview slot') for slot,p,v in db.execute(
        'SELECT slot,ask,sold FROM hourly_seed WHERE item=? AND slot BETWEEN ? AND ? AND learned<=?',
        (item,first,end//HOUR,known))}
    for t,p,v,sure in db.execute('''SELECT t,ask,sold,sure FROM hourly_detail
            WHERE item=? AND t BETWEEN ? AND ? AND learned<=? ORDER BY t''',(item,first*HOUR,end,known)):
        slots[t//HOUR]=(t,p,v,sure,'item API')
    for t,p,v in db.execute('''SELECT h.source_ms,q.ask_copper,s.sold_hour FROM snapshots h
            CROSS JOIN quotes q ON q.snapshot_id=h.id AND q.item_id=?
            LEFT JOIN signals s USING(snapshot_id,item_id)
            WHERE h.market=? AND h.source_ms BETWEEN ? AND ? ORDER BY h.source_ms''',
            (item,MARKET,first*HOUR,end)):
        old = slots.get(t//HOUR)
        same = old and old[0]==t and old[1]==p
        slots[t//HOUR]=(t,p,old[2] if same and v is None else v,old[3] if same else None,'snapshot')
    return [slots[h] for h in sorted(slots)]


def daily_closes(db,item,end,known):
    rows = db.execute('''SELECT day,data FROM candles WHERE item=? AND day>=? AND day<?
                         AND learned<=? ORDER BY day,learned''',(item,end-365*DAY,end//DAY*DAY,known))
    return {day:json.loads(body)[3] for day,body in rows}


def queue(db, stamp, ids):
    with db:
        # Retry transient failures once at the next overview, within normal quotas.
        retries = [r[0] for r in db.execute("""SELECT item FROM history_queue
            WHERE stamp>=? AND stamp<? AND priority>=0 AND status IN
            ('download TimeoutError','download URLError','HTTP 502','HTTP 503','HTTP 504')
            ORDER BY stamp DESC,priority LIMIT 2""",(stamp-HOUR,stamp))]
        db.executemany("INSERT OR IGNORE INTO history_queue VALUES(?,?,?,NULL,'pending')",
                       ((stamp,item,i-2) for i,item in enumerate(retries)))
        db.executemany("INSERT OR IGNORE INTO history_queue VALUES(?,?,?,NULL,'pending')",
                       ((stamp,item,i) for i,item in enumerate(dict.fromkeys(ids)) if i<32))


def reserve(db, now):
    with db:
        db.execute('BEGIN IMMEDIATE')
        resume = db.execute("SELECT resume FROM history_control WHERE id=1").fetchone()
        if resume and resume[0]>now:
            return
        count,last = db.execute("SELECT count(*),max(attempted) FROM history_queue WHERE attempted>?",
                                (now-HOUR,)).fetchone()
        if count>=QUOTA or last is not None and now-last<60000:
            return
        stamp = db.execute("SELECT max(source_ms) FROM snapshots WHERE market=?",(MARKET,)).fetchone()[0]
        if not stamp or not 0<=now-stamp<90*60000:
            return
        for item,latest in db.execute('''SELECT q.item,(SELECT max(stamp) FROM detail_fetch WHERE item=q.item)
            FROM history_queue q WHERE q.stamp=? AND attempted IS NULL ORDER BY priority''',(stamp,)):
            if latest is not None and stamp-latest<6*HOUR:
                continue
            # A response timestamp can be later than its last usable sample.
            tail = db.execute("SELECT max(t) FROM hourly_detail WHERE item=?", (item,)).fetchone()[0]
            hours = min(720, max(1,(stamp-tail+HOUR-1)//HOUR)) if tail else 720
            db.execute("UPDATE history_queue SET attempted=?,status='fetching' WHERE stamp=? AND item=?",
                       (now,stamp,item))
            return stamp,item,hours


def backfill(db, now, fetch, clock):
    job = reserve(db,now)
    if not job:
        return
    stamp,item,hours = job
    status = 'ok'
    phase = 'download'
    try:
        data = fetch(item,hours)
        phase = 'validation'
        if number(data['house']['snapshot'])<stamp:
            raise HistoryError('Stale item response')
        store(db,item,data,clock(),hours)
    except Exception as exc:
        status = "ValueError" if isinstance(exc, HistoryError) else type(exc).__name__
        wait = 5*60000
        if isinstance(exc,HTTPError) and exc.code==429:
            delay = (exc.headers or {}).get('Retry-After','')
            wait = retry_delay(delay,now)
        with db:
            db.execute("INSERT OR REPLACE INTO history_control VALUES(1,?)",(now+wait,))
            if isinstance(exc,HTTPError) and exc.code==429:
                db.execute("INSERT OR REPLACE INTO history_control VALUES(2,?)",(now+wait,))
        # Only expose local validation messages. Never persist URLs or response bodies.
        if isinstance(exc, HTTPError):
            status_text = f"HTTP {exc.code}"
        elif isinstance(exc, json.JSONDecodeError):
            status_text = f"Invalid JSON at offset {exc.pos}"
        elif isinstance(exc, HistoryError):
            status_text = str(exc)
        else:
            status_text = f"{phase} {status}"
    else:
        status_text = status
    with db:
        db.execute('UPDATE history_queue SET status=? WHERE stamp=? AND item=?',(status_text,stamp,item))
    return status


def summary(db):
    count = db.execute('SELECT count(DISTINCT item) FROM detail_fetch').fetchone()[0]
    state = db.execute('SELECT status,item FROM history_queue WHERE attempted IS NOT NULL ORDER BY attempted DESC LIMIT 1').fetchone()
    return dict(items=count,last=f"#{state[1]} {state[0]}" if state else 'pending')


def calendar_update(db, path, learned):
    """Optional local schedule. A schedule is effective from first observation only."""
    from datetime import datetime
    if not path.is_file():
        return
    if path.stat().st_size>256000:
        raise ValueError('Calendar too large')
    windows = []
    for row in json.loads(path.read_text()):
        kind = row['kind']
        start,end = [datetime.fromisoformat(row[k]) for k in ('start','end')]
        if (kind not in ('raid','reset','event') or not start.tzinfo or not end.tzinfo
                or end<=start or len(windows)>=1000):
            raise ValueError('Invalid event window')
        windows.append([kind,int(start.timestamp()*1000),int(end.timestamp()*1000)])
    payload = pack(sorted(windows))
    previous = db.execute('SELECT payload FROM calendars ORDER BY learned DESC LIMIT 1').fetchone()
    if previous!=(payload,):
        with db:
            db.execute("INSERT OR IGNORE INTO calendars VALUES(?,?)",(learned,payload))


def context(db, obs, stamp, known):
    """Use only previously available windows and earlier samples in the matching regime."""
    from datetime import datetime
    from statistics import median_low
    from zoneinfo import ZoneInfo
    tz = ZoneInfo('Europe/Berlin')
    local = datetime.fromtimestamp(stamp/1000,tz)
    schedule = db.execute('SELECT payload FROM calendars WHERE learned<=? ORDER BY learned DESC LIMIT 1',
                          (known,)).fetchone()
    windows = unpack(schedule[0]) if schedule else []
    active = {kind for kind,start,end in windows if start<=stamp<end}
    groups = {k:{} for k in ['weekdayHour','weekPart',*sorted(active)]}
    matches = [(k,a,b) for k,a,b in windows if k in active]
    for t,p,*_ in obs:
        if not p or t//HOUR>=stamp//HOUR:
            continue
        dt = datetime.fromtimestamp(t/1000,tz)
        keys = {k for k,a,b in matches if a<=t<b}
        if (dt.weekday(),dt.hour)==(local.weekday(),local.hour):
            keys.add('weekdayHour')
        if (dt.weekday()>=5)==(local.weekday()>=5):
            keys.add('weekPart')
        for k in keys:
            groups[k].setdefault(dt.date(),[]).append(p)
    return {k:dict(days=len(days),median=median_low([median_low(v) for v in days.values()])
                   if len(days)>=3 else None) for k,days in groups.items()}

def retry_delay(value,now):
    from email.utils import parsedate_to_datetime
    try:
        ms = int(value)*1000 if value.isdigit() else int(parsedate_to_datetime(value).timestamp()*1000)-now
        return max(HOUR,min(ms,2**62))
    except (ValueError,TypeError,OverflowError):
        return HOUR
