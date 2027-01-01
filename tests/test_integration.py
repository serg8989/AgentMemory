import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from agentmemory import connect, integration, store


class IntegrationTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve() / "Пример MCP"
        self.root.mkdir()
        self.home = self.root.parent / "data"
        env = patch.dict(os.environ, AGENTMEMORY_HOME=str(self.home))
        env.start()
        self.addCleanup(env.stop)
        self.db = store.connect()
        self.addCleanup(self.db.close)
        with self.db:
            self.pid = integration.setup(self.db, self.root)

    def capture(self, message="Finished", turn="1", cwd=None):
        with self.db:
            integration.capture(self.db, self.root, "Codex", str(cwd or self.root),
                                "test-session", message, turn)

    def test_retries_and_isolation(self):
        self.capture()
        self.capture()
        self.capture("Elsewhere", "2", self.root.parent)
        sub = self.root / "nested"
        sub.mkdir()
        (sub / ".git").mkdir()
        self.capture("Nested repo", "3", sub)
        self.assertEqual(len(store.entries(self.db, self.pid)), 1)
        with self.db:
            integration.setup(self.db, sub)
        self.assertFalse(integration.recall(self.db, sub))
        self.assertFalse(integration.session_start(self.db, self.root, {
            "hook_event_name": "SessionStart", "cwd": str(self.root.parent)}))

    def test_filter_and_limit(self):
        for idx, value in enumerate([None, " ", "[no-memory] text", "token=sample",
                                     "password: not-a-real-value", "Bearer example"]):
            self.capture(value, str(idx))
        self.assertEqual(store.entries(self.db, self.pid), [])
        for idx in range(10):
            self.capture("x"*5000, str(idx))
        rows = store.entries(self.db, self.pid)
        self.assertEqual(len(rows[0]["body"]), 4000)
        restored = integration.recall(self.db, self.root, startup=True)
        self.assertLess(len(restored), 6000)
        self.assertEqual(restored.count('"kind": "note"'), 4)

    def test_pause_resume(self):
        from agentmemory.server import dispatch
        self.capture()
        with self.db:
            response = dispatch(self.db, {"op": "pause", "project": self.pid})
            self.assertEqual(response["projects"][0]["automatic"], 0)
            self.assertFalse(integration.recall(self.db, self.root))
            response = dispatch(self.db, {"op": "resume", "project": self.pid})
            self.assertEqual(response["projects"][0]["automatic"], 1)
        with self.db:
            integration.pause(self.db, self.root)
        self.capture("Skip", "2")
        self.assertFalse(integration.recall(self.db, self.root))
        with self.db:
            self.assertEqual(integration.setup(self.db, self.root), self.pid)
        self.assertIn("Finished", integration.recall(self.db, self.root))
        self.assertNotIn("Skip", integration.recall(self.db, self.root))

    def test_start_command(self):
        self.capture("Книги")
        config = connect.configuration(self.root, self.home)
        for name in [".claude/settings.local.json", ".codex/hooks.json"]:
            hook = json.loads(config[name])["hooks"]["SessionStart"][0]["hooks"][0]
            data = json.dumps({"hook_event_name": "SessionStart", "cwd": str(self.root)})
            cmd = [hook["command"], *hook["args"]] if "args" in hook else hook["command"]
            result = subprocess.run(cmd, shell=isinstance(cmd, str), cwd=self.root,
                                    input=data.encode(), capture_output=True, check=True, timeout=10)
            response = json.loads(result.stdout)
            self.assertIn("Книги", response["hookSpecificOutput"]["additionalContext"])

    def test_existing_config_untouched(self):
        path = self.root / ".mcp.json"
        path.write_text("{}", encoding="utf8")
        with patch("agentmemory.connect.subprocess.run") as check:
            check.return_value.returncode = 0
            with self.assertRaisesRegex(ValueError, "Existing configuration"):
                connect.install(self.db, self.root)
        self.assertEqual(path.read_text(), "{}")
        self.assertFalse((self.root / ".codex").exists())


@unittest.skipUnless(importlib.util.find_spec("mcp") and sys.version_info >= (3, 11),
                     "Requires the optional MCP SDK and Python 3.11+ for tomllib")
class TransportTest(unittest.IsolatedAsyncioTestCase):
    async def test_roundtrip(self):
        import tomllib
        from mcp.client.session import ClientSession
        from mcp.client.stdio import StdioServerParameters, stdio_client

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve() / "Project A"
            root.mkdir()
            home = root.parent / "memory"
            with patch.dict(os.environ, AGENTMEMORY_HOME=str(home)):
                db = store.connect()
                try:
                    with db:
                        name = connect.install(db, root)
                        self.assertEqual(name, connect.install(db, root))
                finally:
                    db.close()
            for client in ("codex", "claude"):
                if client == "codex":
                    conf = tomllib.loads((root / ".codex/config.toml").read_text(encoding="utf8"))
                    settings = conf["mcp_servers"]["agentmemory"]
                    path = root / ".codex/hooks.json"
                else:
                    conf = json.loads((root / ".mcp.json").read_bytes())
                    settings = conf["mcpServers"]["agentmemory"]
                    path = root / ".claude/settings.local.json"
                args = StdioServerParameters(command=settings["command"], args=settings["args"], cwd=root)
                hook = json.loads(path.read_bytes())["hooks"]["Stop"][0]["hooks"][0]
                event = {"cwd": str(root), "turn_id": "abc", "session_id": client,
                         "last_assistant_message": f"Результат {client}"}
                payload = {k: event[v[2:-1]] for k, v in hook["input"].items()}
                async with stdio_client(args) as (reader, writer):
                    async with ClientSession(reader, writer) as session:
                        await session.initialize()
                        names = {tool.name for tool in (await session.list_tools()).tools}
                        self.assertEqual(names, {"capture_turn", "recall_memory", "save_memory"})
                        for _ in range(2):
                            response = await session.call_tool(hook["tool"], payload)
                            self.assertFalse(response.is_error)
                            self.assertEqual(response.content[0].text, "{}")
                        saved = await session.call_tool("save_memory", {"kind":"task", "body":"Unit test"})
                        self.assertFalse(saved.is_error)
                        result = await session.call_tool("recall_memory", {"query":"РЕЗУЛЬТАТ"})
                        self.assertFalse(result.is_error)
                        self.assertEqual(result.content[0].text.count("Результат codex"), 1)
                        self.assertEqual(result.content[0].text.count("Результат claude"), int(client=="claude"))
            desktop_args = list(settings["args"])
            desktop_args[desktop_args.index("claude")] = "desktop"
            desktop = StdioServerParameters(command=settings["command"], args=desktop_args, cwd=root)
            async with stdio_client(desktop) as (reader, writer):
                async with ClientSession(reader, writer) as session:
                    await session.initialize()
                    tools = {tool.name for tool in (await session.list_tools()).tools}
                    self.assertEqual(tools, {"recall_memory", "save_memory"})
                    data = await session.call_tool("recall_memory", {"query": "Результат codex"})
                    self.assertIn("Результат codex", data.content[0].text)
                    saved = await session.call_tool("save_memory", {"kind": "note", "body": "Chat reply"})
                    self.assertFalse(saved.is_error)
            restore = json.loads((root / ".codex/hooks.json").read_bytes())["hooks"]["SessionStart"][0]["hooks"][0]
            event = {"hook_event_name": "SessionStart", "cwd": str(root)}
            proc = subprocess.run(restore["command"], shell=True, input=json.dumps(event).encode(),
                                  capture_output=True, cwd=root, check=True, timeout=10)
            text = json.loads(proc.stdout)["hookSpecificOutput"]["additionalContext"]
            self.assertIn("Результат claude", text)
            self.assertIn("Chat reply", text)
            self.assertIn("Claude Desktop", text)
            self.assertIn("Unit test", text)
