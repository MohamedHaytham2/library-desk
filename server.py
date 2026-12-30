"""The library desk: a small HTTP server on the standard library, no framework.

Routes
  GET  /                      the page
  GET  /static/<file>         css and js
  GET  /api/search?q=&limit=  prefix search, timed in microseconds
  GET  /api/book/<id>         one record with its hold queue
  POST /api/hold              {"book_id": 12, "member": "سارة"}
  GET  /api/bench             the numbers from results.json
"""
from __future__ import annotations

import json
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import data
from store import Catalog

ROOT = Path(__file__).parent
STATIC = ROOT / "static"
PORT = 8030

BOOKS = data.build()
CATALOG = Catalog(BOOKS)
RESULTS = json.loads((ROOT / "results.json").read_text(encoding="utf-8"))

TYPES = {".css": "text/css; charset=utf-8", ".js": "application/javascript; charset=utf-8",
         ".html": "text/html; charset=utf-8", ".svg": "image/svg+xml"}


class Desk(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        pass

    def send(self, body, status=200, ctype="application/json; charset=utf-8"):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False)
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        url = urlparse(self.path)
        path = url.path
        if path in ("/", "/index.html"):
            return self.send((STATIC / "index.html").read_bytes(), ctype=TYPES[".html"])
        if path.startswith("/static/"):
            name = path[len("/static/"):]
            target = (STATIC / name).resolve()
            if not str(target).startswith(str(STATIC.resolve())) or not target.is_file():
                return self.send({"error": "not found"}, 404)
            return self.send(target.read_bytes(), ctype=TYPES.get(target.suffix, "application/octet-stream"))
        if path == "/api/search":
            query = (parse_qs(url.query).get("q") or [""])[0]
            limit = int((parse_qs(url.query).get("limit") or ["12"])[0])
            limit = max(1, min(limit, 50))
            start = time.perf_counter_ns()
            rows = CATALOG.prefix(query, limit=limit)
            took = (time.perf_counter_ns() - start) / 1000.0
            exact = CATALOG.exact(query) if query.strip() else []
            return self.send({
                "query": query,
                "count": len(rows),
                "took_us": round(took, 1),
                "exact_hit": {"id": exact[0]["id"], "title": exact[0]["title"]} if exact else None,
                "results": [dict(r, holds=len(CATALOG.holds.get(r["id"], ()))) for r in rows],
            })
        if path.startswith("/api/book/"):
            try:
                book_id = int(path.rsplit("/", 1)[1])
            except ValueError:
                return self.send({"error": "bad id"}, 400)
            book = CATALOG.get(book_id)
            if book is None:
                return self.send({"error": "not found"}, 404)
            return self.send(dict(book, queue=list(CATALOG.holds.get(book_id, ()))))
        if path == "/api/bench":
            return self.send(RESULTS)
        if path == "/api/holds":
            return self.send({"rows": CATALOG.hold_list()})
        return self.send({"error": "not found"}, 404)

    def do_POST(self):
        url = urlparse(self.path)
        if url.path != "/api/hold":
            return self.send({"error": "not found"}, 404)
        length = int(self.headers.get("Content-Length") or 0)
        try:
            payload = json.loads(self.rfile.read(length) or b"{}")
            position = CATALOG.add_hold(int(payload["book_id"]), str(payload.get("member", "")))
        except (KeyError, ValueError, json.JSONDecodeError):
            return self.send({"error": "bad request"}, 400)
        return self.send({"position": position, "rows": CATALOG.hold_list()})


def main():
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Desk)
    print(f"desk on http://127.0.0.1:{PORT}  books={len(BOOKS)}  titles={len(CATALOG.keys)}")
    server.serve_forever()


if __name__ == "__main__":
    main()
