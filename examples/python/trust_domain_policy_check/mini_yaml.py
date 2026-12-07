"""A deliberately small YAML subset reader for manifest fixtures. Author: Sandeep Belgavi.

Supports: `---` document separators, block mappings, block sequences of
mappings or scalars, flow sequences of scalars ("[a, b]"), quoted and plain
scalars, and comments on their own line. It does not support anchors, multi-line
strings, flow mappings or tags; use a real YAML parser for those.
"""
import re


def _scalar(s):
    s = s.strip()
    if s.startswith("[") and s.endswith("]"):
        inner = s[1:-1].strip()
        return [_scalar(x) for x in re.findall(r'"[^"]*"|\'[^\']*\'|[^,]+', inner)] if inner else []
    if len(s) >= 2 and s[0] == s[-1] and s[0] in "\"'":
        return s[1:-1]
    if re.fullmatch(r"-?\d+", s):
        return int(s)
    return {"true": True, "false": False, "null": None, "~": None}.get(s, s)


def _parse(lines, i, indent):
    if lines[i][1].startswith("- "):
        out = []
        while i < len(lines) and lines[i][0] == indent and lines[i][1].startswith("- "):
            rest = lines[i][1][2:]
            if ":" in rest and not rest.strip().startswith(("\"", "'")) and re.match(r"^[\w.-]+:(\s|$)", rest):
                lines[i] = (indent + 2, rest)
                value, i = _parse(lines, i, indent + 2)
            else:
                value, i = _scalar(rest), i + 1
            out.append(value)
        return out, i
    out = {}
    while i < len(lines) and lines[i][0] == indent and not lines[i][1].startswith("- "):
        key, _, rest = lines[i][1].partition(":")
        if rest.strip():
            out[key.strip()], i = _scalar(rest), i + 1
        elif i + 1 < len(lines) and lines[i + 1][0] >= indent and (lines[i + 1][0] > indent or lines[i + 1][1].startswith("- ")):
            out[key.strip()], i = _parse(lines, i + 1, lines[i + 1][0])
        else:
            out[key.strip()], i = None, i + 1
    return out, i


def load_all(text):
    docs = []
    for chunk in re.split(r"^---\s*$", text, flags=re.M):
        lines = [(len(l) - len(l.lstrip(" ")), l.strip()) for l in chunk.splitlines() if l.strip() and not l.strip().startswith("#")]
        if lines:
            doc, end = _parse(lines, 0, lines[0][0])
            if end != len(lines):
                raise ValueError(f"unsupported YAML near: {lines[end][1]!r}")
            docs.append(doc)
    return docs
