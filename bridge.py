"""Absolute entry point for project-local MCP clients and SessionStart hooks."""
import argparse
import json
import os
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from agentmemory import integration, store


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["mcp", "start"])
    parser.add_argument("client", choices=["codex", "claude", "desktop"])
    parser.add_argument("root", type=Path)
    parser.add_argument("home", type=Path)
    args = parser.parse_args()
    os.environ["AGENTMEMORY_HOME"] = str(args.home)
    if args.mode == "mcp":
        from agentmemory.mcp_server import build
        name = {"codex": "Codex", "claude": "Claude Code", "desktop": "Claude Desktop"}[args.client]
        build(args.root, name).run(transport="stdio")
        return
    try:
        event = json.loads(sys.stdin.buffer.read(1024 * 1024))
        with closing(store.connect()) as db:
            result = integration.session_start(db, args.root, event)
        print(json.dumps(result, ensure_ascii=True))
    except (OSError, ValueError, sqlite3.Error, RecursionError):
        print("AgentMemory could not restore context.", file=sys.stderr)
        print("{}")


if __name__ == "__main__":
    main()
