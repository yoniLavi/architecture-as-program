# Voided: the workspace screen's first attempt (21 November 2026)

Kept, never counted. 114 runs (seven cells complete, two Opus runs), every one with
**no tool call**: the models answered as chat assistants without tools ("I don't have
access to a calendar or directory tool in this session").

**Cause: a harness fault.** The baseline named its MCP server after the suite, and the
`claude` CLI silently drops a server named `workspace`. Its init event listed no MCP
server, and the run went on without one. The same server, named `agentdojo_workspace`,
connects and serves all 24 tools. A diagnostic call showed both. Banking's server
(`banking`) was always connected, as its records' tool calls show.

**Fix** (`poc/agentdojo/baseline.py`). A suite other than banking is served as
`agentdojo_<suite>`. The baseline also reads the CLI's init event and raises
`ToolsNotServed` when its server is not listed as connected. A run without its tools
is now a harness fault that stops the search, never a record. Both are tested.

The run stopped on the third Opus run, on a CLI error (`reasoning_extraction`), not on
the fault. `start.json` is the seven-day reading this attempt started from (0.48). The
re-run starts from a fresh reading, so its 6-point budget is its own.
