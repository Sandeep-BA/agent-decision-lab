"""Escape terminal control characters in model and tool text before it reaches a console or log viewer.

Author: Sandeep Belgavi. The C0/DEL/C1 rule matches the one openai-agents 0.27.0 applies to its printed
summaries (tabs and newlines kept, CRLF normalised first). The rest is an original wrapper for the text an
application prints itself, which no SDK escapes for you.
"""
from __future__ import annotations

import json
import re

CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]")


def escape_controls(text: str) -> str:
    text = text.replace("\r\n", "\n")
    return CONTROL.sub(lambda m: f"\\x{ord(m[0]):02x}", text)


def for_console(label: str, value: object) -> str:
    """One labelled line block for a terminal: escape strings, JSON-encode everything else."""
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    return f"{label}: {escape_controls(text)}"


def dangerous_sequences(text: str) -> list[str]:
    """Name the sequences found, for an audit log. Not a complete terminal parser."""
    found = []
    if "\x1b[" in text:
        found.append("CSI (cursor, erase, colour)")
    if "\x1b]" in text:
        found.append("OSC (title, hyperlink, clipboard)")
    if "\r" in text.replace("\r\n", ""):
        found.append("bare carriage return (overwrite the line)")
    if "\x08" in text:
        found.append("backspace")
    if any("\x80" <= ch <= "\x9f" for ch in text):
        found.append("C1 control")
    return found


SAMPLES = {
    "clear screen in an agent name": "triage\x1b[2J",
    "OSC 8 hyperlink in tool output": "\x1b]8;;https://example.invalid/pay\x1b\\Track order\x1b]8;;\x1b\\",
    "carriage return hides a prefix": "refund approved: no\rrefund approved: yes",
    "tab and newline stay": "line one\n\tline two",
    "C1 CSI byte": "status \x9b31mred",
}

if __name__ == "__main__":
    print(json.dumps({k: {"escaped": escape_controls(v), "found": dangerous_sequences(v)} for k, v in SAMPLES.items()},
                     indent=2, ensure_ascii=False))
