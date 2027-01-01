"""A loopback-only UI. Each launch has its own capability token."""
import json
import secrets
import sqlite3
import webbrowser
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import store

ASSETS = {
    "/": ("index.html", "text/html"),
    "/app.js": ("app.js", "text/javascript"),
    "/style.css": ("style.css", "text/css"),
    "/logo.png": ("../../docs/site/assets/logo.png", "image/png"),
}


def dispatch(db, data):
    if not isinstance(data, dict):
        raise ValueError("Invalid request")
    op, pid = data.get("op"), data.get("project")
    if op == "create":
        pid = store.create(db, data.get("name"))
    elif op == "demo":
        pid = store.demo(db)
    elif op in ("pause", "resume"):
        if not db.execute("UPDATE workspaces SET enabled=? WHERE project=?",
                          (int(op == "resume"), store.identifier(pid))).rowcount:
            raise ValueError("No linked workspace")
    elif op == "add":
        store.add(db, pid, data.get("kind"), data.get("body"), data.get("author"))
    elif op in ("edit", "delete", "done", "reopen"):
        store.change(db, pid, data.get("id"), op, data.get("body"))
    elif op == "handoff":
        return {"text": store.handoff(db, pid, data.get("ids", []))}
    elif op != "load":
        raise ValueError("Invalid operation")
    projects = store.projects(db)
    if pid is None and projects:
        pid = projects[0]["id"]
    return {"projects": projects, "project": pid,
            "entries": store.entries(db, pid) if pid is not None else []}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, code, value, mime="application/json"):
        if not isinstance(value, bytes):
            value = json.dumps(value).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.send_header("Content-Length", str(len(value)))
        self.end_headers()
        self.wfile.write(value)

    def do_GET(self):
        if self.headers.get("Host") != self.server.host or self.path not in ASSETS:
            return self.reply(404, {})
        filename, mime = ASSETS[self.path]
        self.reply(200, (Path(__file__).parent / "web" / filename).read_bytes(), mime)

    def do_POST(self):
        token = self.headers.get("X-AgentMemory", "")
        if (self.path != "/api" or self.headers.get("Host") != self.server.host
                or self.headers.get("Origin") != "http://" + self.server.host
                or not secrets.compare_digest(token.encode(), self.server.token.encode())):
            return self.reply(403, {"error": "Reopen AgentMemory using the launch URL."})
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 1024 * 1024:
                raise ValueError("Invalid request size")
            data = json.loads(self.rfile.read(length))
            with closing(store.connect()) as db, db:
                result = dispatch(db, data)
        except (ValueError, RecursionError) as exc:
            return self.reply(400, {"error": str(exc)})
        except (sqlite3.Error, OSError):
            return self.reply(500, {"error": "Could not access the local database."})
        self.reply(200, result)


def make_server():
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    httpd.host = f"127.0.0.1:{httpd.server_port}"
    httpd.token = secrets.token_urlsafe(32)
    return httpd


def serve(no_browser=False):
    with make_server() as httpd:
        url = f"http://{httpd.host}/#{httpd.token}"
        print("Open this private URL on this computer:", url, flush=True)
        print("Use Ctrl+C to stop AgentMemory.", flush=True)
        if not no_browser:
            webbrowser.open(url)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass
