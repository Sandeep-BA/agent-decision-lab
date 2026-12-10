"""Flag Rego packages that define a set-valued single-value rule and a `contains` rule at the same reference,
the shape named in OPA advisory GHSA-3286-9922-cjp3 (fixed in OPA 1.23.2).

Author: Sandeep Belgavi. A line-based heuristic, not a Rego parser: it reports candidates for a person
to read. It normalises variable segments such as `[u]` and literal segments such as `.alice` to `*`
so that `roles[u].granted` and `roles.alice.granted` are compared as the same reference shape.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ASSIGN = re.compile(r"^\s*([A-Za-z_][\w\.\[\]\"]*)\s*:=\s*(.+?)(?:\s+if\b.*)?$")
CONTAINS = re.compile(r"^\s*([A-Za-z_][\w\.\[\]\"]*)\s+contains\s+")
SETLIKE = re.compile(r"^\{|\&|(?<![\w])-(?![\w>])|\bintersection\(|\bunion\(")


def shape(ref: str) -> str:
    parts = re.split(r"\.|\[", ref.replace("]", ""))
    head, rest = parts[0], parts[1:]
    return head + "".join(".*" if i < len(rest) - 1 else "." + p for i, p in enumerate(rest)) if rest else head


def scan(text: str) -> list[dict]:
    single, multi = {}, {}
    for n, line in enumerate(text.splitlines(), 1):
        line = line.split("#", 1)[0].rstrip()
        m = ASSIGN.match(line)
        if m and SETLIKE.search(m.group(2).strip()):
            single.setdefault(shape(m.group(1)), []).append((n, line.strip()))
        m = CONTAINS.match(line)
        if m:
            multi.setdefault(shape(m.group(1)), []).append((n, line.strip()))
    return [{"ref_shape": k, "single_value": single[k], "contains": multi[k]} for k in sorted(set(single) & set(multi))]


def main(paths: list[str]) -> int:
    hits = 0
    for p in paths:
        for f in sorted(Path(p).rglob("*.rego")) if Path(p).is_dir() else [Path(p)]:
            for h in scan(f.read_text(encoding="utf-8")):
                hits += 1
                print(f"{f}: {h['ref_shape']}")
                for n, line in h["single_value"] + h["contains"]:
                    print(f"  line {n}: {line}")
    print(f"{hits} candidate reference(s)")
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:] or ["policies"]))
