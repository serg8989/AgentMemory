<p align="center"><img src="docs/site/assets/logo.png" alt="" width="96"></p>
<h1 align="center">AgentMemory</h1>
<p align="center"><strong>Switch coding agents without explaining the project again.</strong></p>
<p align="center">
  <a href="https://serg8989.github.io/AgentMemory/">Interactive demo</a> ·
  <a href="https://github.com/serg8989/AgentMemory/releases/tag/v0.3.0">Windows installer</a> ·
  <a href="docs/ru.md">Русская инструкция</a> ·
  <a href="docs/mcp.md">MCP setup</a> ·
  <a href="https://github.com/serg8989/AgentMemory/issues/1">Give feedback</a>
</p>

Keep decisions, notes and unfinished tasks in a local SQLite notebook. Start with a Markdown handoff, then enable a local MCP server for the project you choose.

| Workflow | What happens |
| --- | --- |
| Codex and Claude Code | After approval, hooks save final replies and restore recent context in new sessions. |
| Claude Desktop chat | Ask Claude to recall a decision or save a note using MCP tools. |
| Cursor and other text-based assistants | Review and paste a [Markdown handoff](docs/example.md). |

**First testers wanted.** [Try the browser demo](https://serg8989.github.io/AgentMemory/#demo) without installing anything. Paste the sample decision and task into a new chat. Ask what to test next. Did it remember both? [Share a quick report](https://github.com/serg8989/AgentMemory/issues/new?template=first-run.yml) or [leave a comment](https://github.com/serg8989/AgentMemory/issues/1).

![AgentMemory dashboard showing a fictional reading app and its handoff preview](docs/dashboard.png)

## Run locally

### Windows x64

Download the [v0.3.0 installer and checksum](https://github.com/serg8989/AgentMemory/releases/tag/v0.3.0). The unsigned installer bundles Python and the MCP SDK. It installs for the current user. Launch **AgentMemory** from Start and choose **Try demo**. Your notebook stays in your profile when you uninstall.

### From source · Python 3.10+

From a checkout of this repository, run the following commands.

```sh
git clone https://github.com/serg8989/AgentMemory.git
cd AgentMemory
python -m agentmemory ui
```

Windows users can also double-click **Start AgentMemory.cmd** in the project folder. On macOS and Linux, use `python3` if needed. No package installation, account or API key is required.

The dashboard opens in your browser. Keep the terminal open and press **Ctrl+C** there to stop. For manual browser launch, run `python -m agentmemory ui --no-browser` and open the private URL printed in your terminal.

## Optional automatic memory for Codex and Claude Code

For a source installation, run these commands from the AgentMemory checkout to enable memory for this folder only.

```sh
python -m pip install -r requirements-mcp.txt
python -m agentmemory connect
```

With the Windows installer, use PowerShell in your chosen project instead. Check that the generated settings will stay out of version control before committing any files.

```powershell
& "$env:LOCALAPPDATA\Programs\AgentMemory\python.exe" -I -X utf8 -m agentmemory connect
```

Open the project in each client. Review and approve the local server and hooks before testing. The **Stop** hook sends the final assistant message to the local MCP server. **SessionStart** passes recent project history to the next session, which can share it with the other model provider. Pause both directions from the dashboard or run `python -m agentmemory pause` from the source checkout.

Read [the setup and privacy guide](docs/mcp.md) before enabling this for sensitive work. The manual dashboard and CLI still use only the Python standard library.

## Try a handoff

1. Choose **Try demo** for a fictional reading app, or create a project and add a decision, task or note.
2. Search with **Ctrl+K**. Check **Include** on the entries you want to share. Completed tasks are excluded. **Select all** includes all active entries in the project, even those hidden by search.
3. Review **Context handoff**. Choose **Copy context** or download the Markdown file.
4. Paste it into your next session with a specific request, such as “Read these decisions and propose a test for the first open task.”

The demo starts with all sample entries selected. Your own projects start with an empty selection. Changing projects resets the selection. Checkboxes control manual exports only. A linked workspace has a separate pause button for automatic memory.

## Use the CLI

The dashboard and the CLI share a database. Run the commands from the AgentMemory directory. Refresh the dashboard after writing from the CLI.

```sh
python -m agentmemory init Books
python -m agentmemory add Books decision "Use ISBN as the book ID" --author "Claude Code"
python -m agentmemory add Books task "Test duplicate imports" --author Codex
python -m agentmemory list Books --search imports
python -m agentmemory handoff Books
```

The CLI exports all active entries by default. To narrow the handoff, use IDs from `list`. Replace the sample IDs with yours.

```sh
python -m agentmemory projects
python -m agentmemory handoff Books --only 1 2
python -m agentmemory done Books 2
python -m agentmemory reopen Books 2
```

## Where the data goes

The database is a plain SQLite file called `memory.sqlite3`. Keep secrets out of entries and command history. Review the full preview before sharing. Your clipboard, downloaded files and third-party agents have their own privacy settings.

| Platform | Default directory |
| --- | --- |
| Windows | `%LOCALAPPDATA%\AgentMemory` |
| macOS | `~/Library/Application Support/AgentMemory` |
| Linux | `$XDG_DATA_HOME/agentmemory` or `~/.local/share/agentmemory` |

Set `AGENTMEMORY_HOME` to choose another directory. Keep it outside version-controlled folders. Stop the app before copying the database for a backup. The dashboard listens only on 127.0.0.1 and uses a new private URL each launch. Anyone with access to the local file can read it.

## Development

Run `python -m unittest discover -s tests -v` for the storage, CLI and HTTP tests. Tests use temporary data. For UI changes, follow the [browser checklist](docs/testing.md).

The transport test runs with Python 3.11+ and the optional MCP SDK. To report a bug, [open an issue](https://github.com/serg8989/AgentMemory/issues/new) using fictional data. Omit local configuration files, private launch URLs and real handoffs.

## License

[MIT](LICENSE) © 2027 serg8989. Bundled dependencies retain their respective licenses.
