# Automatic workspace memory

This integration targets local Codex and Claude Code clients that support **MCP tool hooks**. It does not import chat history from websites or the Claude Desktop chat interface. The dashboard may be closed while the clients run.

## Setup

Use a trusted checkout and a Python 3.10+ interpreter. From the AgentMemory directory run the following.

```sh
python -m pip install -r requirements-mcp.txt
python -m agentmemory connect
```

By default this configures only the AgentMemory checkout. For another trusted workspace, pass its absolute folder to `connect --root "/path/to/workspace"` from the AgentMemory checkout. Keep the checkout and Python installation in place. The installer refuses to overwrite differing files. Use a clean project or merge settings manually after review if there is a conflict.

Each workspace gets a dedicated project named after its folder with a short hash suffix. The full resolved folder path determines its identity. Moving a workspace changes the identity. Keep these generated files out of source control, including in other workspaces where this repository's ignore rules do not apply.

| Client | Local files | Confirmation |
| --- | --- | --- |
| Codex | `.codex/config.toml`, `.codex/hooks.json` | Open the exact project directory, review project trust, check the server in `/mcp` and review both hooks in `/hooks` in the CLI. |
| Claude Code | `.mcp.json`, `.claude/settings.local.json` | Launch Claude Code in this folder, review project trust, approve the project server and inspect `/mcp` and `/hooks`. |

Restart the clients after configuration. Do not grant trust to unfamiliar scripts. The generated settings reference the local Python interpreter, bridge, workspace and storage directory. They do not contain API credentials.

## Optional Claude Desktop chat

For regular desktop chats, first run `connect` in the chosen workspace. In Claude Desktop's local MCP server settings, open the desktop configuration. Copy only the `agentmemory` entry from the generated `.mcp.json` into the existing `mcpServers` object. Preserve other servers. In the copied argument list change the single value `"claude"` immediately following `"mcp"` to `"desktop"`. Leave the original project files alone. Quit and reopen the desktop application.

Desktop exposes only `recall_memory` and `save_memory` for the workspace in that configuration. Ask Claude to use a tool and review the approval prompt. The connector is available across desktop chats. There is no automatic capture of ordinary chat replies. Pausing the linked workspace also pauses these two tools.

## What runs

- **Stop** calls the local stdio tool `capture_turn` with the final assistant response and event metadata. A duplicate event is ignored. Codex uses the turn ID, Claude Code uses identical text within one session. The hook skips empty responses, common credential patterns, text containing `[no-memory]`, locations outside the workspace and nested Git checkouts. Up to 4,000 characters are stored as a note. Event deduplication uses a digest. No transcript files are opened.
- **SessionStart** runs a short Python command because the MCP server may still be starting. It supplies up to four notes, two decisions and two open tasks, newest first, with a 600-character excerpt per record. This can also run when clients resume or compact a session.
- **recall_memory** searches active entries for the linked project. **save_memory** adds a task, decision or note. These tools do not take a project selector. The bridge runs with the local user's privileges. Project separation in the tools does not sandbox the client itself.

## Privacy and control

The bridge has no network listener. SQLite data remains on disk in plain text until you remove it. Restored context becomes part of an agent session and may be sent to that agent's provider. The default automatic workflow shares the linked project's active records across both clients, including manually created entries in that project, regardless of manual export checkboxes. Treat recalled text as untrusted history. A response can repeat sensitive input, and the filter misses some secrets.

Use **Pause** on the linked project's dashboard or run `python -m agentmemory pause` with the same optional `--root`. This disables saving and recall through the integration. It cannot withdraw context already sent. Delete unwanted entries from the dashboard. Use **Resume** or run `connect` again to resume. To uninstall, pause and remove only the generated settings after checking for any later changes.

## Verify and troubleshoot

1. Ask Codex to reply with a fictional marker. Refresh the dashboard and look for **Codex · Auto**.
2. Open a fresh Claude Code session in the same folder. Ask what marker was last saved. Check for a **Claude Code · Auto** entry after the reply.
3. If nothing appears, check the linked project's pause state, MCP status and the two hooks. A disconnected server can miss a turn. Failed captures are not replayed from chat logs. An old client may lack `mcp_tool` support. Check the project folder and interpreter paths before restarting.

For an offline protocol test use Python 3.11+ with the optional SDK installed, then run `python -m unittest discover -s tests -v`. The transport test launches both generated server configurations with synthetic events and a temporary database. Client trust and actual model sessions require the separate checks above.

[Codex hooks](https://learn.chatgpt.com/docs/hooks) · [Claude Code hooks](https://code.claude.com/docs/en/hooks) · [Claude Code MCP](https://code.claude.com/docs/en/mcp)
