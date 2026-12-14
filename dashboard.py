"""Loopback-only dashboard and hourly collector for GoblinQuant."""

import json
import logging
import threading
import time
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import goblinquant as g
import trading

ASSETS = Path(__file__).with_name("ui")
ROUTES = {"/": ("index.html", "text/html"), "/style.css": ("style.css", "text/css"),
          "/app.js": ("app.js", "text/javascript")}
SCENARIOS = ("conservative", "optimistic")


def clock():
    return time.time_ns() // 1_000_000


class Changed(Exception):
    pass


class Dashboard:
    def __init__(self, path=g.DATABASE, fetch=g.download, now=clock):
        self.path, self.fetch, self.now = path, fetch, now
        self.lock = threading.Lock()
        self.stopped = threading.Event()
        self.busy = False
        self.error = None
        self.next_check = 0
        with closing(g.open_db(path)) as db:
            prior = db.execute("SELECT attempted_ms FROM polls WHERE market=?", (g.MARKET,)).fetchone()
            if prior:
                self.next_check = prior[0] + g.HOUR
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.server.dashboard = self
        self.address = f"127.0.0.1:{self.server.server_port}"
        self.url = "http://" + self.address

    def start(self, background=True):
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        if background:
            threading.Thread(target=self.collect, daemon=True).start()

    def close(self):
        self.stopped.set()
        self.server.shutdown()
        self.server.server_close()

    def collect(self):
        while not self.stopped.is_set():
            if self.now() >= self.next_check:
                self.poll()
            # Recheck wall time after waking from sleep. Never replay missed requests.
            self.stopped.wait(20)

    def poll(self):
        with self.lock:
            now = self.now()
            if self.busy or now < self.next_check:
                return False
            self.busy = True
            self.next_check = now + g.HOUR
        try:
            with closing(g.open_db(self.path)) as db:
                g.sync(db, now, self.fetch)
                last = db.execute("SELECT attempted_ms FROM polls WHERE market=?", (g.MARKET,)).fetchone()
                self.next_check = last[0] + g.HOUR
            self.error = None
        except Exception as exc:
            logging.exception("Market import failed")
            self.error = f"Import failed ({type(exc).__name__}). Previous data retained."
        finally:
            self.busy = False
        return True

    def report(self, scenario, confirm=None):
        if scenario not in SCENARIOS:
            raise ValueError("Invalid scenario")
        with self.lock, closing(g.open_db(self.path)) as db:
            now = self.now()
            result = trading.run(db, g.MARKET, now, g.STALE_AFTER, False, scenario)
            version = trading.preview_id(result, scenario)
            applied = None
            if confirm is not None:
                if confirm != version or not (result["deals"] or result["sales"]):
                    raise Changed()
                applied = trading.run(db, g.MARKET, now, g.STALE_AFTER, True, scenario,
                                      expected=version)
                result = trading.run(db, g.MARKET, now, g.STALE_AFTER, False, scenario)
                version = trading.preview_id(result, scenario)
            return dict(market=g.status(db, now), preview=result, version=version,
                        working=self.busy, error=self.error, nextCheck=self.next_check,
                        applied=None if not applied else [len(applied["deals"]), len(applied["sales"])])


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, status, data, mime="application/json"):
        body = data if isinstance(data, bytes) else json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime+"; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'; base-uri 'none'")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def handle_request(self):
        app = self.server.dashboard
        if self.headers.get("Host") != app.address:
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
        if self.path == "/sync" and post:
            return self.reply(200, {"started": app.poll()})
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
