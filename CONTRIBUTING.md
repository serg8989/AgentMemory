# Help improve AgentMemory

Start with the [first-run test](https://github.com/serg8989/AgentMemory/issues/1). A short report is useful even if installation failed.

For a bug, include your OS, the installation method, the client version, steps using fictional data and the expected and actual result. Keep private launch URLs, credentials, chat transcripts and generated client settings out of public reports.

For code changes, use a topic branch, explain the behavior you changed and run `python -m unittest discover -s tests -v`. To include MCP transport tests, use Python 3.11+ with `requirements-mcp.txt` installed. Follow the [dashboard checklist](docs/testing.md) for UI changes. Please check `git diff --cached` for local settings before committing.
