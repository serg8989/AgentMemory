import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from http.client import HTTPConnection
from unittest.mock import patch

from agentmemory import store
from agentmemory.server import make_server


class MemoryTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        env = patch.dict(os.environ, AGENTMEMORY_HOME=temp.name)
        env.start()
        self.addCleanup(env.stop)
        self.db = store.connect()
        self.addCleanup(self.db.close)
        with self.db:
            self.a = store.create(self.db, "Orbit")
            self.b = store.create(self.db, "Other")

    def test_handoff(self):
        store.add(self.db, self.b, "note", "different project")
        store.add(self.db, self.a, "decision", "Use SQLite")
        task = store.add(self.db, self.a, "task", "Ship")
        self.assertIn("- [ ] Ship", store.handoff(self.db, self.a, [task]))
        self.assertNotIn("SQLite", store.handoff(self.db, self.a, [task]))
        self.assertNotIn("SQLite", store.handoff(self.db, self.a, []))
        store.change(self.db, self.a, task, "done")
        text = store.handoff(self.db, self.a)
        self.assertIn("SQLite", text)
        self.assertNotIn("different project", text)
        self.assertNotIn("Ship", text)
        with self.assertRaises(ValueError):
            store.handoff(self.db, self.a, [task])
        store.change(self.db, self.a, task, "reopen")
        self.assertIn("Ship", store.handoff(self.db, self.a))

    def test_project_isolation(self):
        eid = store.add(self.db, self.a, "task", "Draft")
        for op in ("delete", "done", "edit"):
            with self.assertRaises(ValueError):
                store.change(self.db, self.b, eid, op, "Overwrite")
        with self.assertRaises(ValueError):
            store.handoff(self.db, self.b, [eid])
        self.assertIn("Draft", store.handoff(self.db, self.a))

    def test_input(self):
        for body in (" ", None, "x" * 8001, "bad\0"):
            with self.assertRaises(ValueError):
                store.add(self.db, self.a, "note", body)
        with self.assertRaises(ValueError):
            store.create(self.db, "Orbit")
        with self.assertRaises(ValueError):
            store.add(self.db, self.a, "other", "text")

    def test_search_edit_delete(self):
        eid = store.add(self.db, self.a, "note", "one")
        store.change(self.db, self.a, eid, "edit", "ПРИВЕТ\nмир")
        self.assertEqual(len(store.entries(self.db, self.a, "привет")), 1)
        store.change(self.db, self.a, eid, "delete")
        self.assertEqual(store.entries(self.db, self.a), [])

    def test_cli(self):
        def run(*args):
            return subprocess.check_output([sys.executable, "-m", "agentmemory", *args], text=True)
        run("add", "Orbit", "decision", "Build", "--author", "Codex")
        self.assertIn("Build (Codex", run("handoff", "Orbit"))
        self.assertNotIn("Build", run("handoff", "Other"))

    def test_local_api(self):
        server = make_server()
        self.addCleanup(server.server_close)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.shutdown)
        conn = HTTPConnection(server.host, timeout=5)
        self.addCleanup(conn.close)

        def call(origin, token, payload):
            conn.request("POST", "/api", json.dumps(payload),
                         {"Origin": origin, "X-AgentMemory": token})
            res = conn.getresponse()
            return res.status, json.loads(res.read())

        url = "http://" + server.host
        self.assertEqual(call(url, "", {"op": "load"})[0], 403)
        self.assertEqual(call("https://example.org", server.token, {"op": "load"})[0], 403)
        self.assertEqual(call(url, server.token, {"op": "bad"})[0], 400)
        status, data = call(url, server.token, {"op": "demo"})
        self.assertEqual(status, 200)
        self.assertEqual(len(data["entries"]), 5)
        self.assertEqual(call(url, server.token, {"op": "demo"})[0], 400)
        self.assertEqual(len(store.projects(self.db)), 3)
