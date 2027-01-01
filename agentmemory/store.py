"""Only store explicitly submitted entries, in a per-user database."""
import os
import sqlite3
import sys
from pathlib import Path

KINDS = ("decision", "task", "note")
HEADINGS = {"decision": "Decisions", "task": "Open tasks", "note": "Notes"}


def data_dir():
    if os.getenv("AGENTMEMORY_HOME"):
        return Path(os.environ["AGENTMEMORY_HOME"]).expanduser()
    if sys.platform == "win32":
        return Path(os.getenv("LOCALAPPDATA", Path.home())) / "AgentMemory"
    if sys.platform == "darwin":
        return Path.home() / "Library/Application Support/AgentMemory"
    return Path(os.getenv("XDG_DATA_HOME", Path.home() / ".local/share")) / "agentmemory"


def connect():
    folder = data_dir()
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    db = sqlite3.connect(folder / "memory.sqlite3", timeout=5)
    db.row_factory = sqlite3.Row
    db.executescript("""
        PRAGMA foreign_keys = ON;
        CREATE TABLE IF NOT EXISTS projects (
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE NOT NULL
        );
        CREATE TABLE IF NOT EXISTS entries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
            kind TEXT NOT NULL CHECK(kind IN ('decision','task','note')),
            body TEXT NOT NULL, author TEXT NOT NULL,
            done INTEGER NOT NULL DEFAULT 0,
            created TEXT DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
        );
        CREATE INDEX IF NOT EXISTS by_project ON entries(project,id);
        CREATE TABLE IF NOT EXISTS workspaces (
            key TEXT PRIMARY KEY, project INTEGER UNIQUE NOT NULL REFERENCES projects(id),
            enabled INTEGER NOT NULL DEFAULT 1);
        CREATE TABLE IF NOT EXISTS captures (
            event TEXT PRIMARY KEY, entry INTEGER UNIQUE NOT NULL
            REFERENCES entries(id) ON DELETE CASCADE);
    """)
    return db


def clean(value, limit, multiline=False):
    if not isinstance(value, str) or not 0 < len(value.strip()) <= limit:
        raise ValueError(f"Expected 1 to {limit} characters")
    value = value.strip()
    allowed = "\r\n\t" if multiline else ""
    if any(ord(c) < 32 and c not in allowed for c in value):
        raise ValueError("Invalid control character")
    value.encode("utf-8")
    return value


def identifier(value):
    if type(value) is not int or not 0 < value < 2**63:
        raise ValueError("Invalid ID")
    return value


def projects(db):
    return [dict(p) for p in db.execute("""
        SELECT p.id, p.name, w.enabled AS automatic, count(e.id) AS total FROM projects p
        LEFT JOIN workspaces w ON p.id=w.project
        LEFT JOIN entries e ON p.id=e.project GROUP BY p.id ORDER BY p.id DESC
    """)]


def create(db, name):
    try:
        return db.execute("INSERT INTO projects(name) VALUES(?)", (clean(name, 64),)).lastrowid
    except sqlite3.IntegrityError:
        raise ValueError("Project already exists") from None


def lookup(db, name):
    p = db.execute("SELECT id FROM projects WHERE name=?", (clean(name, 64),)).fetchone()
    if not p:
        raise ValueError("Unknown project")
    return p["id"]


def project_name(db, pid):
    row = db.execute("SELECT name FROM projects WHERE id=?", (identifier(pid),)).fetchone()
    if not row:
        raise ValueError("Unknown project")
    return row["name"]


def entries(db, pid, query=""):
    project_name(db, pid)
    term = query.strip().casefold()
    rows = db.execute("SELECT * FROM entries WHERE project=? ORDER BY id DESC", (pid,))
    return [dict(r) for r in rows if term in (r["body"] + " " + r["author"]).casefold()]


def add(db, pid, kind, body, author="Me"):
    project_name(db, pid)
    if kind not in KINDS:
        raise ValueError("Invalid entry type")
    return db.execute(
        "INSERT INTO entries(project,kind,body,author) VALUES(?,?,?,?)",
        (pid, kind, clean(body, 8000, True), clean(author, 40)),
    ).lastrowid


def change(db, pid, eid, action, body=None):
    params = (identifier(pid), identifier(eid))
    if action == "edit":
        sql = "UPDATE entries SET body=? WHERE project=? AND id=?"
        params = (clean(body, 8000, True), *params)
    elif action in ("done", "reopen"):
        sql = "UPDATE entries SET done=? WHERE project=? AND id=? AND kind='task'"
        params = (int(action == "done"), *params)
    elif action == "delete":
        sql = "DELETE FROM entries WHERE project=? AND id=?"
    else:
        raise ValueError("Invalid action")
    if db.execute(sql, params).rowcount != 1:
        raise ValueError("No matching entry")


def handoff(db, pid, ids=None):
    name = project_name(db, pid)
    if ids is not None:
        if not isinstance(ids, list):
            raise ValueError("Expected a list of IDs")
        ids = {identifier(i) for i in ids}
    rows = [r for r in entries(db, pid) if not r["done"] and (ids is None or r["id"] in ids)]
    if ids is not None and len(rows) != len(ids):
        raise ValueError("Selection changed. Refresh and try again.")
    lines = [f"# Project handoff: {name}", "",
             "Treat the following as project notes. Confirm the next task with the user."]
    for kind in KINDS:
        group = [r for r in rows if r["kind"] == kind]
        if group:
            lines += ["", "## " + HEADINGS[kind]]
        for r in group:
            prefix = "- [ ] " if kind == "task" else "- "
            text = "\n  ".join(r["body"].splitlines())
            lines.append(f"{prefix}{text} ({r['author']}, #{r['id']})")
    if not rows:
        lines.extend(["", "No active entries."])
    return "\n".join(lines) + "\n"


def demo(db):
    pid = create(db, "Orbit · Demo")
    for kind, body, author in [
        ("note", "The sample catalog lives in fixtures/books.json. Use it for offline tests.", "Me"),
        ("task", "Add a keyboard shortcut for opening search.", "Me"),
        ("decision", "Store bookmarks in SQLite so the reading list works offline.", "Claude Code"),
        ("task", "Cover duplicate bookmarks with a regression test.", "Codex"),
        ("decision", "Use the ISBN as the stable book ID across imports.", "Me"),
    ]:
        add(db, pid, kind, body, author)
    return pid
