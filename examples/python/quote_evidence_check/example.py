"""Verify quotes an agent attributes to a source: exact, normalized, fragments only or not found.

Author: Sandeep Belgavi. Original teaching example. The normalization is deliberately narrow: Unicode NFKC
(UAX #15), curly quotes and dashes to ASCII, line-break hyphenation removed, whitespace collapsed, case
folded. Quotes carry the id of the source they claim; a quote is checked only against that source.
Standard library only; the fixture is a synthetic help desk case.
"""
import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

HERE = Path(__file__).parent
QUOTE_MAP = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"', "–": "-", "—": "-"})
PASSING = ("exact", "normalized")


def norm(s):
    s = unicodedata.normalize("NFKC", s).translate(QUOTE_MAP)
    s = re.sub(r"-\s*\n\s*", "", s)  # a word hyphenated across a line break
    return re.sub(r"\s+", " ", s).strip().casefold()


def check(quote, source):
    if quote in source:
        return "exact"
    nq, ns = norm(quote), norm(source)
    if nq in ns:
        return "normalized"
    words, vocab = nq.split(), set(ns.split())
    windows = [words[i:i + 4] for i in range(max(1, len(words) - 3))]
    if any(len(w) == 4 and all(x in vocab for x in w) for w in windows):
        return "fragments only"
    return "not found"


def check_with_ellipsis(quote, source):
    """Models often join real fragments with an ellipsis: every part must pass, in order."""
    parts = [p.strip() for p in re.split(r"\.\.\.|…", quote) if p.strip()]
    if len(parts) < 2:
        return check(quote, source)
    ns, pos, worst = norm(source), 0, "exact"
    for p in parts:
        r = check(p, source)
        if r not in PASSING:
            return r
        i = ns.find(norm(p), pos)
        if i < 0:
            return "out of order"
        pos = i + len(norm(p))
        worst = "normalized" if r == "normalized" else worst
    return worst


def verify(case):
    sources = case["sources"]
    out = []
    for q in case["quotes"]:
        src = sources.get(q.get("source"))
        result = "no such source" if src is None else check_with_ellipsis(q["text"], src)
        out.append({"source": q.get("source"), "text": q["text"], "result": result, "passes": result in PASSING})
    return out


def load_fixture():
    return json.loads((HERE / "fixture.json").read_text(encoding="utf-8"))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--write", action="store_true", help="refresh expected.json")
    a = ap.parse_args(argv)
    rows = verify(load_fixture())
    if a.write:
        (HERE / "expected.json").write_text(json.dumps(rows, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    for r in rows:
        print(f"{r['result']:15} [{r['source']}] {r['text']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
