"""Runs only against an installation in a clean CI environment."""
import asyncio
import json
import os
import sys
import threading
import urllib.request
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from agentmemory import connect, store
from agentmemory.server import make_server
from mcp.client.session import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client


async def check():
    assert Path(store.__file__).resolve().is_relative_to(Path(sys.executable).parent)
    assert os.environ.get("AGENTMEMORY_HOME")
    with TemporaryDirectory() as tmp:
        root = Path(tmp).resolve() / "Демо проект"
        root.mkdir()
        with closing(store.connect()) as db, db:
            connect.install(db, root)
        config = json.loads((root / ".mcp.json").read_bytes())["mcpServers"]["agentmemory"]
        params = StdioServerParameters(command=config["command"], args=config["args"], cwd=root)
        async with stdio_client(params) as (r, w):
            async with ClientSession(r, w) as session:
                await session.initialize()
                result = await session.call_tool("save_memory", {"kind":"decision", "body":"Offline"})
                assert not result.is_error
                result = await session.call_tool("recall_memory", {"query":"Offline"})
                assert "Offline" in result.content[0].text
    with make_server() as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            for path in ("/", "/logo.png", "/app.js", "/style.css"):
                with urllib.request.urlopen("http://" + server.host + path, timeout=5) as response:
                    assert response.status == 200 and len(response.read()) > 100
        finally:
            server.shutdown()


if __name__ == "__main__":
    asyncio.run(check())
