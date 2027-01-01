"""Run with python -m agentmemory."""
import argparse
import sqlite3
from contextlib import closing

from . import __version__, store


def main():
    parser = argparse.ArgumentParser(prog="agentmemory")
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("ui", help="Open the local dashboard").add_argument("--no-browser", action="store_true")
    commands.add_parser("projects", help="List projects")
    for name in ("init", "add", "list", "done", "reopen", "handoff"):
        cmd = commands.add_parser(name)
        cmd.add_argument("project")
        if name == "add":
            cmd.add_argument("kind", choices=store.KINDS)
            cmd.add_argument("body")
            cmd.add_argument("--author", default="Me")
        elif name == "list":
            cmd.add_argument("--search", default="")
        elif name in ("done", "reopen"):
            cmd.add_argument("id", type=int)
        elif name == "handoff":
            cmd.add_argument("--only", nargs="+", type=int, metavar="ID")
    a = parser.parse_args()
    action = a.command
    try:
        if action == "ui":
            from .server import serve
            return serve(a.no_browser)
        with closing(store.connect()) as db, db:
            if action == "init":
                print("Created project", store.create(db, a.project))
            elif action == "projects":
                for project in store.projects(db):
                    print(project["name"], project["total"], sep="\t")
            else:
                pid = store.lookup(db, a.project)
                if action == "add":
                    print("Saved entry", store.add(db, pid, a.kind, a.body, a.author))
                elif action == "list":
                    for r in store.entries(db, pid, a.search):
                        label = "done" if r["done"] else r["kind"]
                        print(f"#{r['id']} [{label}] {r['body']} ({r['author']})")
                elif action == "handoff":
                    print(store.handoff(db, pid, a.only), end="")
                else:
                    store.change(db, pid, a.id, action)
                    print("Updated entry", a.id)
    except (ValueError, OSError, sqlite3.Error) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
