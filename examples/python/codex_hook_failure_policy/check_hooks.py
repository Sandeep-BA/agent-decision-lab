"""Author: Sandeep Belgavi.

Check a hooks.json file against the onFailure rules stated by the Codex rust-v0.173.0 failure
policy tests: a handler with onFailure "block" must be synchronous and attached to one of the
eleven events that support blocking. Codex rejects the others at load time; this check finds
them before you ship the file. Usage: python check_hooks.py hooks.json
"""
import json
import sys

BLOCKABLE_EVENTS = {"PreToolUse", "PermissionRequest", "PostToolUse", "PreCompact", "PostCompact", "SessionStart",
                    "UserPromptSubmit", "SubagentStart", "SubagentStop", "Stop", "Interrupt"}
HANDLER_TYPES = {"command", "mcp_tool"}
POLICIES = {"continue", "block"}


def problems(config):
    out = []
    for event, groups in config.get("hooks", {}).items():
        for g, group in enumerate(groups):
            for h, handler in enumerate(group.get("hooks", [])):
                where = f"{event}[{g}].hooks[{h}]"
                policy = handler.get("onFailure", "continue")
                if policy not in POLICIES:
                    out.append(f"{where}: onFailure must be continue or block, got {policy!r}")
                    continue
                if handler.get("type") not in HANDLER_TYPES:
                    out.append(f"{where}: unsupported handler type {handler.get('type')!r}")
                if policy != "block":
                    continue
                if handler.get("async") is True:
                    out.append(f"{where}: onFailure block requires a synchronous handler")
                if event not in BLOCKABLE_EVENTS:
                    out.append(f"{where}: onFailure block is not supported on {event}")
    return out


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8") as f:
        found = problems(json.load(f))
    print("\n".join(found) or "ok")
    sys.exit(1 if found else 0)
