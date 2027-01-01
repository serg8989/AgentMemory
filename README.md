# AgentMemory

**Carry decisions and unfinished tasks from one coding session to the next.**

AgentMemory keeps a local notebook for each project. Select the entries you want another agent to see, review the Markdown and paste it into Codex, Claude Code, Cursor or any text-based assistant.

[Русская инструкция](docs/ru.md) · [Example handoff](docs/example.md) · **v0.1.0 preview** · Python 3.10+ · Standard library only

![AgentMemory dashboard showing a fictional reading app and its handoff preview](docs/dashboard.png)

## Run locally

From a checkout of this repository, run the following commands.

```sh
git clone https://github.com/serg8989/AgentMemory.git
cd AgentMemory
python -m agentmemory ui
```

Windows users can also double-click **Start AgentMemory.cmd** in the project folder. On macOS and Linux, use `python3` if needed. No package installation, account or API key is required.

The dashboard opens in your browser. Keep the terminal open and press **Ctrl+C** there to stop. For manual browser launch, run `python -m agentmemory ui --no-browser` and open the private URL printed in your terminal.

## Try a handoff

1. Choose **Try demo** for a fictional reading app, or create a project and add a decision, task or note.
2. Search with **Ctrl+K**. Check **Include** on the entries you want to share. Completed tasks are excluded. **Select all** includes all active entries in the project, even those hidden by search.
3. Review **Context handoff**. Choose **Copy context** or download the Markdown file.
4. Paste it into your next session with a specific request, such as “Read these decisions and propose a test for the first open task.”

The demo starts with all sample entries selected. Your own projects start with an empty selection. Changing projects resets the selection. The author is a label you provide. AgentMemory does not connect to your agent accounts or read their logs.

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

This early version focuses on manual handoffs. There is no background capture, automated chat import, cloud sync or model inference. To report a bug, [open an issue](https://github.com/serg8989/AgentMemory/issues/new) using fictional data. Omit private launch URLs and real handoffs.

## License

No license has been granted for this preview.
