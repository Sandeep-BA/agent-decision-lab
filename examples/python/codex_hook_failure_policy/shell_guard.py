"""Author: Sandeep Belgavi.

A fail-loud PreToolUse guard for shell commands, for use with `onFailure: "block"` (Codex
rust-v0.173.0 or later). Three outcomes only: a deny decision, an empty object that lets the call
proceed, or an uncaught exception (non-zero exit) that a blocking hook policy turns into a blocked
tool call. Never catch-all and print {}: that turns a crash into a pass.

The regex checks are a teaching fixture, not a shell parser or a security boundary.
An optional path scanner stands in for a network dependency; GUARD_SCANNER=down simulates an
outage of that dependency.
"""
import json
import os
import re
import sys

DENY = [re.compile(p) for p in (r"\brm\s+-rf\s+/", r"\bcurl\b.*\|\s*sh\b", r"AKIA[0-9A-Z]{16}")]
REPO_ROOT = "/work/order-exports"


class ScannerUnavailable(RuntimeError):
    pass


def scan_paths(command, mode):
    """Stand-in for a remote scanner that flags absolute paths outside the repository."""
    if mode == "down":
        raise ScannerUnavailable("path scanner did not answer")
    outside = [t for t in command.split() if t.startswith("/") and not t.startswith(REPO_ROOT)]
    return f"path outside the repository: {outside[0]}" if outside else None


def deny(reason):
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                   "permissionDecisionReason": reason}}


def decide(event, scanner_mode="off"):
    command = event["tool_input"]["command"]  # KeyError on malformed input: exit non-zero
    if not isinstance(command, str):
        raise TypeError("tool_input.command must be a string")
    for pattern in DENY:
        if pattern.search(command):
            return deny(f"blocked by {pattern.pattern}")
    if scanner_mode != "off":
        finding = scan_paths(command, scanner_mode)
        if finding:
            return deny(finding)
    return {}


if __name__ == "__main__":
    print(json.dumps(decide(json.load(sys.stdin), os.environ.get("GUARD_SCANNER", "off"))))
