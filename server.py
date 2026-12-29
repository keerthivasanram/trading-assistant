"""Celes demo server. Python standard library only: run `python server.py`, open http://127.0.0.1:8099"""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock
from urllib.parse import parse_qsl, unquote, urlsplit

from engine import data, funds, market, mtf
from engine.delivery import FAST, SLOW, Delivery, average

WEB = Path(__file__).parent / "web"
FILES = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"), "/app.css": ("app.css", "text/css"),
         "/charts.js": ("charts.js", "text/javascript"), "/icon.png": ("icon.png", "image/png")}
FIRST, START = 200, 420


class App:
    def __init__(self):
        self.m, self.lock = data.build(), Lock()
        self.reset()

    def reset(self):
        self.d, self.day = Delivery(self.m), START
        for day in range(FIRST, START + 1):
            self.d.step(day)

    def advance(self, n):
        for _ in range(min(n, data.DAYS - 1 - self.day)):
            self.day += 1
            self.d.step(self.day)

    def state(self):
        return {"date": self.m["days"][self.day], "days_left": data.DAYS - 1 - self.day, "delivery": self.d.view(self.day),
                "mtf": mtf.view(self.m, self.day, START), "funds": funds.view(self.m, self.day), "market": market.view(self.m, self.day)}

    def stock(self, name):
        c = self.m["stocks"][name]["candles"]
        span = range(self.day - 180, self.day + 1)

        def line(n):
            return [{"time": c[i]["time"], "value": round(average(c, i, n), 2)} for i in span]
        return {"name": name, "candles": [c[i] for i in span], "fast": line(FAST), "slow": line(SLOW),
                "orders": [o for o in self.d.orders if o["name"] == name and o["date"] >= c[span[0]]["time"]]}


APP = App()


class Handler(BaseHTTPRequestHandler):
    def send(self, code, body, kind="application/json"):
        body = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        url = urlsplit(self.path)
        if url.path in FILES:
            name, kind = FILES[url.path]
            return self.send(200, (WEB / name).read_bytes(), kind)
        with APP.lock:
            if url.path == "/api/state":
                return self.send(200, APP.state())
            if url.path.startswith("/api/stock/"):
                name = unquote(url.path[11:])
                return self.send(200, APP.stock(name)) if name in APP.m["stocks"] else self.send(404, {"error": "Unknown share"})
        if url.path == "/api/mtf":
            try:
                q = {k: float(v) for k, v in parse_qsl(url.query)}
                return self.send(200, mtf.position(**q))
            except (ValueError, TypeError, OverflowError) as e:
                return self.send(400, {"error": str(e)})
        self.send(404, {"error": "Not found"})

    def do_POST(self):
        actions = {"/api/next": lambda: APP.advance(1), "/api/month": lambda: APP.advance(21), "/api/reset": APP.reset,
                   "/api/pause": lambda: setattr(APP.d, "paused", not APP.d.paused)}
        if self.path not in actions:
            return self.send(404, {"error": "Not found"})
        with APP.lock:
            actions[self.path]()
            self.send(200, APP.state())

    def log_message(self, *args):
        pass


class Server(ThreadingHTTPServer):
    request_queue_size = 64      # the default of 5 refuses connections when several pages load at once


if __name__ == "__main__":
    print("Celes demo: http://127.0.0.1:8099  (Ctrl+C to stop)")
    Server(("127.0.0.1", 8099), Handler).serve_forever()
