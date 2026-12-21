"""Loopback-only dashboard and hourly collector for GoblinQuant."""

import errno
import json
import logging
import threading
import time
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import goblinquant as g
import trading
import paper_report
import market_lab
import archive_sweep
import visit_search
import visit_audit
import validation
import bridge
import history

ASSETS = Path(__file__).with_name("ui")
ROUTES = {"/lab.js": ("lab.js", "text/javascript"), "/": ("index.html", "text/html"), "/style.css": ("style.css", "text/css"),
          "/app.js": ("app.js", "text/javascript")}
SCENARIOS = trading.SCENARIOS + trading.TRIAL


DEFAULT_PORT = 50701


def parse_port(value):
    text = str(value).strip()
    if text.isascii() and text.isdecimal() and len(text) <= 5 and 1024 <= int(text) <= 65535:
        return int(text)
    raise ValueError("Enter a port number from 1024 to 65535.")


def saved_port(value):
    try:
        return parse_port(value)
    except ValueError:
        return DEFAULT_PORT


def clock():
    return time.time_ns() // 1_000_000


class Changed(Exception):
    pass


class Dashboard:
    def __init__(self, path=g.DATABASE, fetch=g.download, now=clock, port=DEFAULT_PORT):
        self.path, self.fetch, self.now = path, fetch, now
        self.lock = threading.Lock()
        self.replay_lock = threading.Lock()
        self.stopped = threading.Event()
        self.busy = False
        self.error = None
        self.paper_error = None
        self.queued_stamp = None
        self.study = None
        self.sweep_after = 0
        self.portfolio_stamp = None
        self.pause_search = threading.Event()
        self.search_error = None
        self.audit_error = None
        self.validation_error = None
        self.portfolio_worker = None
        self.next_check = 0
        with closing(g.open_db(path)) as db:
            prior = db.execute("SELECT attempted_ms FROM polls WHERE market=?", (g.MARKET,)).fetchone()
            if prior:
                self.next_check = prior[0] + g.HOUR
        # Port zero is reserved for isolated tests, including the packaged smoke test.
        self.port = 0 if port == 0 else parse_port(port)
        self.server = None
        try:
            self.server = self._bind(self.port)
            self.port = self.server.server_port
        except OSError as exc:
            if self.port == 0 or exc.errno not in (errno.EADDRINUSE, errno.EACCES):
                raise
            logging.warning("Dashboard unavailable on port %d: %s", self.port, exc)

    @property
    def address(self):
        return f"127.0.0.1:{self.port}"

    @property
    def url(self):
        return "http://" + self.address if self.server else None

    def _bind(self, port):
        server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
        server.dashboard = self
        return server

    @staticmethod
    def _serve(server):
        threading.Thread(target=server.serve_forever, args=(0.1,), daemon=True).start()

    def change_port(self, port):
        """Switch listeners on the menu thread without restarting the collector."""
        port = parse_port(port)
        old = self.server
        if old and port == self.port:
            return
        new = self._bind(port)
        try:
            self._serve(new)
        except Exception:
            new.server_close()
            raise
        self.server, self.port = new, port
        if old:
            old.shutdown()
            old.server_close()

    def start(self, background=True):
        if self.server:
            self._serve(self.server)
        if background:
            threading.Thread(target=self.collect, daemon=True).start()

    def close(self):
        self.stopped.set()
        if self.server:
            self.server.shutdown()
            self.server.server_close()
            self.server = None

    def automate(self, enabled=None):
        with self.lock, closing(g.open_db(self.path)) as db:
            changed = trading.cycle(db, g.MARKET, self.now(), g.STALE_AFTER, enabled)
            if enabled is False:
                self.pause_search.set()
            elif enabled is True:
                self.pause_search.clear()
                self.portfolio_stamp = None
            self.paper_error = None
            return changed

    def process(self):
        try:
            self.automate()
        except Exception:
            logging.exception("All paper portfolios rolled back")
            self.paper_error = "Simulation failed. All portfolios unchanged. Retrying shortly."

    def collect(self):
        self.process()  # Resume even when a recent poll prevents another download.
        while not self.stopped.is_set():
            if self.now() >= self.next_check:
                self.poll()
            elif self.paper_error:
                self.process()
            if self.fetch is g.download and not self.busy:
                try:
                    self.enrich()
                except Exception:
                    logging.exception("History refresh deferred")
            # Recheck wall time after waking from sleep. Never replay missed requests.
            self.stopped.wait(20)

    def enrich(self):
        with closing(g.open_db(self.path)) as db:
            stamp = db.execute("SELECT max(source_ms) FROM snapshots WHERE market=?",(g.MARKET,)).fetchone()[0]
            now = self.now()
            if not stamp or not 0<=now-stamp<g.STALE_AFTER:
                return
            if stamp!=self.queued_stamp:
                plan = bridge.recommendations(self.path,now)
                held = db.execute("""SELECT DISTINCT item FROM paper_positions
                    WHERE market=? AND remaining>0 ORDER BY item""",(g.MARKET,)).fetchall()
                candidates = [d["item"] for d in plan["deals"]]
                history.queue(db,stamp,candidates[:6]+[item for item, in held]+candidates[6:])
                self.queued_stamp = stamp
            history.backfill(db,now,g.detail,self.now)
            enabled = trading.automatic(db, g.MARKET)
        if enabled and (not self.study or self.study["stamp"] != stamp) and self.replay_lock.acquire(False):
            try:
                result = market_lab.automatic_study(self.path, self.now())
                if result:
                    self.study = result
            except Exception:
                logging.exception("Automatic item study failed")
                self.study = dict(stamp=stamp, error="Replay failed. See local log.")
            finally:
                self.replay_lock.release()

        if enabled and now >= self.sweep_after and self.replay_lock.acquire(False):
            try:
                self.sweep_after = now + 5*60000
                if archive_sweep.next_item(self.path,now):
                    self.sweep_after = now + 20000
            finally:
                self.replay_lock.release()

        if (enabled and self.portfolio_stamp != stamp and
                (self.portfolio_worker is None or not self.portfolio_worker.is_alive())):
            self.portfolio_stamp = stamp
            self.portfolio_worker = threading.Thread(target=self.portfolio_study,args=(now,),daemon=True)
            self.portfolio_worker.start()

    def portfolio_study(self, now):
        # Independent read-only connection so imports and UI replays can proceed.
        def stopped():
            return self.stopped.is_set() or self.pause_search.is_set()

        def audit():
            try:
                visit_audit.update(self.path,self.now(),stopped)
                self.audit_error = None
            except Exception:
                self.audit_error = "Schedule audit deferred. See market.log."
                logging.exception("Schedule audit deferred until next snapshot")

        try:
            validation.update(self.path,now,stopped)
            self.validation_error = None
        except Exception:
            self.validation_error = "Weekly comparison deferred until the next import."
            logging.exception("Weekly comparison deferred")
        # Capture a completed 0.5.6 search before a new daily ranking starts.
        audit()
        try:
            self.search_error = None
            baseline = archive_sweep.daily_portfolio(self.path,now)
            visit_search.search(self.path,now,baseline,stopped)
            if not self.audit_error:
                audit()
        except Exception:
            self.search_error = "Visit comparison deferred. See market.log."
            logging.exception("Portfolio study deferred until next snapshot")

    def poll(self):
        with self.lock:
            now = self.now()
            if self.busy or now < self.next_check:
                return False
            self.busy = True
            self.next_check = now + g.HOUR
        try:
            with closing(g.open_db(self.path)) as db:
                try:
                    history.calendar_update(db,self.path.with_name("calendar.json"),now)
                except (ValueError,OSError,KeyError,TypeError):
                    logging.warning("Invalid optional calendar. Keeping previous schedule.")
                g.sync(db, now, self.fetch)
                last = db.execute("SELECT attempted_ms FROM polls WHERE market=?", (g.MARKET,)).fetchone()
                retry = db.execute("SELECT resume FROM history_control WHERE id=2").fetchone()
                self.next_check = max(last[0]+g.HOUR if last else now+g.HOUR,retry[0] if retry else 0)
            self.error = None
            self.process()
        except Exception as exc:
            logging.exception("Market import failed")
            self.error = f"Import failed ({type(exc).__name__}). Previous data retained."
        finally:
            self.busy = False
        return True

    def copy_report(self):
        return paper_report.render(self.path, self.now())

    def report(self, scenario, confirm=None):
        if scenario not in SCENARIOS:
            raise ValueError("Invalid scenario")
        with self.lock, closing(g.open_db(self.path)) as db:
            now = self.now()
            result = trading.run(db, g.MARKET, now, g.STALE_AFTER, False, scenario)
            version = trading.preview_id(result, scenario)
            applied = None
            if confirm is not None:
                if scenario in trading.TRIAL or trading.automatic(db, g.MARKET) or confirm != version or not (result["deals"] or result["sales"] or result["listings"]):
                    raise Changed()
                applied = trading.run(db, g.MARKET, now, g.STALE_AFTER, True, scenario,
                                      expected=version)
                result = trading.run(db, g.MARKET, now, g.STALE_AFTER, False, scenario)
                version = trading.preview_id(result, scenario)
            latest = db.execute("SELECT latest FROM ah_checks WHERE market=?",(g.MARKET,)).fetchone()
            try:
                price_status = bridge.price_status(self.path,now)
            except Exception:
                logging.exception("Cannot read price check status")
                price_status = None
            return dict(market=g.status(db, now), preview=result, version=version,ahStatus=price_status,
                        ahSource=bridge.source(db),ahLatest=json.loads(latest[0]) if latest and latest[0] else None,
                        validation=validation.latest(self.path,now),validationError=self.validation_error,
                        visitSearch=visit_search.latest(self.path,now),searchError=self.search_error,
                        visitAudit=visit_audit.latest(self.path,now),auditError=self.audit_error,
                        study=self.study, portfolio=archive_sweep.portfolio_result(self.path,now),
                        sweep=archive_sweep.progress(self.path,now), working=self.busy, error=self.paper_error or self.error, nextCheck=self.next_check,
                        automation=trading.comparison(db, g.MARKET, now),
                        applied=None if not applied else [len(applied["deals"]), len(applied["sales"])])


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, status, data, mime="application/json"):
        body = data if isinstance(data, bytes) else json.dumps(data).encode()
        self.send_response(status)
        if mime == "application/zip":
            self.send_header("Content-Disposition", 'attachment; filename="GoblinQuant.zip"')
            self.send_header("Content-Type", mime)
        else:
            self.send_header("Content-Type", mime+"; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'; base-uri 'none'")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def handle_request(self):
        app = self.server.dashboard
        if self.server is not app.server or self.headers.get("Host") != app.address:
            return self.reply(403, "Invalid host")
        post = self.command == "POST"
        if post and (self.headers.get("Origin") != app.url or self.headers.get("X-GQ") != "paper"):
            return self.reply(403, "Invalid origin")
        if self.path in ROUTES and not post:
            name, mime = ROUTES[self.path]
            body = (ASSETS/name).read_bytes()
            if name == "index.html":
                body = body.replace(b"__VERSION__", g.VERSION.encode("ascii"))
            return self.reply(200, body, mime)
        if self.path == "/GoblinQuant.zip" and not post:
            return self.reply(200, bridge.archive(), "application/zip")
        if post and self.path in ("/ah-source/general","/ah-source/adaptive-v3"):
            selected = self.path.rsplit("/",1)[1]
            bridge.set_source(app.path,selected)
            return self.reply(200,dict(source=selected))
        if self.path == "/check-code" and not post:
            try:
                return self.reply(200,bridge.checks(app.path,app.now()))
            except ValueError as exc:
                return self.reply(400,str(exc))
            except Exception:
                logging.exception("Could not prepare check code")
                return self.reply(500,"Could not read the latest market data.")
        if self.path.startswith("/lab/"):
            parts = self.path.split("/")
            try:
                if not post and self.path == "/lab/items":
                    return self.reply(200, market_lab.catalog(app.path))
                if len(parts) == 5 and not post and parts[2] == "item":
                    return self.reply(200, market_lab.item_history(app.path,int(parts[3]),int(parts[4])))
                if len(parts)==4 and post and parts[2]=="request":
                    item = int(parts[3])
                    with closing(g.open_db(app.path)) as db, db:
                        row = db.execute("""SELECT h.source_ms FROM snapshots h
                            JOIN signals s ON s.snapshot_id=h.id WHERE h.market=? AND s.item_id=?
                            AND h.source_ms=(SELECT max(source_ms) FROM snapshots WHERE market=?)""",
                            (g.MARKET,item,g.MARKET)).fetchone()
                        if not row or not 0<=app.now()-row[0]<g.STALE_AFTER:
                            raise ValueError("Select a commodity in the fresh overview.")
                        db.execute("""INSERT INTO history_queue VALUES(?,?,-1,NULL,'pending')
                            ON CONFLICT(stamp,item) DO UPDATE SET priority=-1""",(row[0],item))
                    return self.reply(200,"Requested · cached histories refresh at most every 6 hours.")
                if post and ((len(parts) in (5,7) and parts[2] in ("replay","portfolio"))
                             or (len(parts) in (8,9,10) and parts[2]=="portfolio")):
                    if not app.replay_lock.acquire(blocking=False):
                        return self.reply(409, "A backtest is already running.")
                    try:
                        result = market_lab.replay(app.path,int(parts[3]),int(parts[4]),app.now(),
                            *map(int,parts[5:7]),vendor=parts[2]=="portfolio",sessions=tuple(map(int,parts[7:])))
                    finally:
                        app.replay_lock.release()
                    return self.reply(200,result)
                return self.reply(404, "Unknown analysis route")
            except ValueError as exc:
                return self.reply(400, str(exc))
            except Exception:
                logging.exception("Market analysis failed")
                return self.reply(500, "Could not read local market history.")
        if self.path == "/report" and not post:
            try:
                return self.reply(200, app.copy_report().encode("utf-8"), "text/plain")
            except Exception:
                logging.exception("Could not export simulation report")
                return self.reply(500, "Could not read the local portfolios.")
        if self.path == "/sync" and post:
            return self.reply(200, {"started": app.poll()})
        if post and self.path in ("/auto/start", "/auto/pause"):
            try:
                app.automate(self.path == "/auto/start")
                return self.reply(200, {"ok": True})
            except Exception:
                logging.exception("Could not change paper trading mode")
                return self.reply(500, "Could not change simulation mode.")
        scenario = self.path.removeprefix("/api/")
        if not self.path.startswith("/api/") or scenario not in SCENARIOS:
            return self.reply(404, "Unknown route")
        try:
            data = app.report(scenario, self.headers.get("If-Match", "") if post else None)
        except (Changed, trading.PreviewChanged):
            return self.reply(409, "Preview changed. Review the refreshed list.")
        except Exception:
            logging.exception("Could not load portfolio")
            return self.reply(500, "Could not read the local database.")
        return self.reply(200, data)

    do_GET = do_POST = handle_request
