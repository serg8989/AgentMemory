"""Create local client config without rewriting any existing user configuration."""
import json
import os
import shlex
import subprocess
import sys
from pathlib import Path

from . import store, integration

BRIDGE = Path(__file__).resolve().parents[1] / "bridge.py"


def start_command(argv):
    if os.name != "nt":
        return shlex.join(argv)
    # Avoid shell expansion in either cmd.exe or PowerShell.
    if any(c in part for part in argv for c in '"%$^&|<>\n\r`'):
        raise ValueError("Choose a Windows path without shell metacharacters")
    exe, *args = argv
    if " " in exe or "(" in exe or ")" in exe:
        exe = "python"
    return " ".join([exe] + [f'"{a}"' for a in args])


def configuration(root, home):
    exe = sys.executable

    def arguments(mode, client):
        return ["-I", "-X", "utf8", str(BRIDGE), mode, client, str(root), str(home)]

    def hooks(client):
        argv = arguments("start", client)
        start = {"type": "command", "timeout": 10}
        if client == "claude":
            start.update(command=exe, args=argv)
        else:
            start.update(command=start_command([exe, *argv]))
        fields = {"cwd": "${cwd}", "session": "${session_id}",
                  "message": "${last_assistant_message}"}
        if client == "codex":
            fields["turn"] = "${turn_id}"
        stop = {"type": "mcp_tool", "server": "agentmemory", "tool": "capture_turn",
                "input": fields, "timeout": 15}
        return {"hooks": {"SessionStart": [{"hooks": [start]}], "Stop": [{"hooks": [stop]}]}}

    def encode(obj):
        return json.dumps(obj, ensure_ascii=False, indent=2) + "\n"

    toml = ("[mcp_servers.agentmemory]\n"
            f"command = {json.dumps(exe, ensure_ascii=False)}\n"
            f"args = {json.dumps(arguments('mcp', 'codex'), ensure_ascii=False)}\n"
            "startup_timeout_sec = 30\n")
    mcp = {"mcpServers": {"agentmemory": {"type": "stdio", "command": exe,
                                           "args": arguments("mcp", "claude")}}}
    return {".codex/config.toml": toml, ".codex/hooks.json": encode(hooks("codex")),
            ".mcp.json": encode(mcp), ".claude/settings.local.json": encode(hooks("claude"))}


def install(db, folder):
    root = Path(folder).resolve(strict=True)
    if not root.is_dir():
        raise ValueError("Expected a workspace folder")
    if subprocess.run([sys.executable, "-I", "-c", "from mcp.server.mcpserver import MCPServer"],
                      capture_output=True).returncode:
        raise ValueError("Install the MCP SDK: python -m pip install -r requirements-mcp.txt")
    configs = configuration(root, store.data_dir().resolve())
    missing = []
    for name, content in configs.items():
        path = root / name
        if path.is_symlink() or path.parent.resolve() != path.parent:
            raise ValueError(f"Refusing linked configuration path: {name}")
        if path.exists():
            if not path.is_file() or path.read_text(encoding="utf-8") != content:
                raise ValueError(f"Existing configuration differs: {name}. No settings changed.")
        else:
            missing.append((path, content))
    pid = integration.setup(db, root)
    for path, content in missing:
        path.parent.mkdir(exist_ok=True)
        with path.open("x", encoding="utf-8", newline="\n") as f:
            f.write(content)
    return store.project_name(db, pid)
