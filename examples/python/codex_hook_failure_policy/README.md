# Codex 0.173.0 Lets a Failed PreToolUse Hook Block the Tool

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Codex 0.173.0 Lets a Failed PreToolUse Hook Block the Tool* (https://aicassindra.com/blogs/agents/codex_0_173_hook_failure_block.html).

`shell_guard.py` is the guard from the article: it reads a PreToolUse event as JSON on stdin and has exactly three outcomes, a deny decision, an empty object that lets the call proceed, or an uncaught exception with a non-zero exit. That third outcome is what `"onFailure": "block"` turns into a blocked tool call on Codex rust-v0.173.0 or later. An optional path scanner stands in for a network dependency, and `GUARD_SCANNER=down` simulates its outage. `check_hooks.py` checks a `hooks.json` file against the rules stated in the release's failure-policy tests: a blocking handler must be synchronous, must be a `command` or `mcp_tool` handler and must be attached to one of the eleven events that support blocking. `hooks.json` is a valid example; `hooks.invalid.json` contains four mistakes.

## Prerequisites

CPython 3.11 or newer (recorded with 3.13.5). Standard library only; nothing to install. Codex itself is not needed and is not run.

## Commands

From this directory:

```text
echo '{"tool_input": {"command": "ls"}}' | python shell_guard.py      # prints {}
python check_hooks.py hooks.json                                       # prints ok, exits 0
python check_hooks.py hooks.invalid.json                               # lists 4 problems, exits 1
python -m unittest -v test_example.py
```

## Expected output

The tests start the guard as a subprocess, as Codex does. A safe command exits 0 with `{}`. `rm -rf /`, a download piped to `sh` and a key-shaped token (built at run time) exit 0 with a deny decision. Malformed input (missing `tool_input`, a non-string command, invalid JSON) and a scanner outage exit non-zero with nothing on stdout. The config check reports the asynchronous blocking guard, blocking on `SessionEnd`, blocking on `PreModelRequest` and an unknown `onFailure` value.

## Limitations

The regex checks are a teaching fixture, not a shell parser or a security boundary: quoting, alternate commands and indirect execution evade them. Use sandbox permissions and structured action adapters for enforcement. The event list and rules come from reading the rust-v0.173.0 tests, not from running Codex; confirm one blocked tool call manually on the version you deploy, and confirm the tool name your installation exposes before relying on the `^Bash$` matcher. Views are my own and do not represent any employer, past or present.

## Configuration

`.env.example` documents the optional `GUARD_SCANNER` setting. No secrets are needed.
