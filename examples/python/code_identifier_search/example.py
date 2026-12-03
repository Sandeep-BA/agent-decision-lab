"""Code identifier search: how a lexical index tokenizes identifiers decides what a coding agent can find.

Author: Sandeep Belgavi. Original teaching example with two parts:
  * probe: SQLite FTS5 (standard library sqlite3) indexes four synthetic snippets four ways and runs six queries.
  * model: a port of the lab's simplified tokenizer model (labs/_shared/daily-20261203-model.js, idsearch)
    over eight synthetic snippets, with recall and precision against a list of relevant snippets.
Standard library only; nothing is downloaded or contacted.
"""
import argparse
import json
import re
import sqlite3
import sys
from pathlib import Path

HERE = Path(__file__).parent

# --- Part 1: SQLite FTS5 probe -------------------------------------------------------------
DOCS = {
    "refunds.py": "def issueRefund(order_id, amount): return ledger.post(order_id, -amount)",
    "returns.py": "def open_return_case(case_id): queue.put(case_id)",
    "gift.py": "class GiftCardRefundPolicy: allow_cash = False",
    "notes.md": "Refund rules for returns are described in the help desk guide.",
}
QUERIES = ["refund", "issueRefund", "issuerefund", "open_return_case", "case", "gift card"]


def split_identifiers(text):
    text = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", text)      # issueRefund -> issue Refund
    text = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1 \2", text)   # HTTPClient -> HTTP Client
    return text.replace("_", " ")                             # open_return_case -> open return case


def phrase(s):
    return '"' + s.replace('"', '""') + '"'


def fts(tokenizer, index_tf, query_tf):
    db = sqlite3.connect(":memory:")
    db.execute(f"CREATE VIRTUAL TABLE code USING fts5(path, body, tokenize = {tokenizer!r})")
    for path, body in DOCS.items():
        db.execute("INSERT INTO code VALUES (?, ?)", (path, index_tf(body)))
    return {q: sorted(r[0] for r in db.execute("SELECT path FROM code WHERE code MATCH ?", (query_tf(q),))) for q in QUERIES}


def probe():
    same = lambda s: s
    return {
        "A unicode61, raw text": fts("unicode61", same, phrase),
        "B unicode61 tokenchars _": fts("unicode61 tokenchars '_'", same, phrase),
        "C split identifiers only": fts("unicode61", split_identifiers, lambda q: phrase(split_identifiers(q))),
        "D original plus split, query either form": fts(
            "unicode61", lambda s: s + "\n" + split_identifiers(s), lambda q: phrase(q) + " OR " + phrase(split_identifiers(q))),
    }


# --- Part 2: the lab model -------------------------------------------------------------------
CORPUS = [
    ("refunds.py", "def issueRefund(order_id, amount): return ledger.post(order_id, -amount)"),
    ("returns.py", "def open_return_case(case_id): queue.put(case_id)"),
    ("gift.py", "class GiftCardRefundPolicy: allow_cash = False"),
    ("notes.md", "Refund rules for returns are described in the help desk guide."),
    ("client.java", "HTTPClient retryClient = HTTPClient.newBuilder().build();"),
    ("v2.ts", "export function v2RefundTotal(lines) { return sumLines(lines) }"),
    ("orders.sql", "SELECT order_id, refund_total FROM order_refunds WHERE case_id = $1"),
    ("readme.md", "Use the HTTP client wrapper; never call the refund ledger directly."),
]


def split_ids(s, acronyms, digits):
    t = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", s)
    if acronyms == "split":
        t = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1 \2", t)
    if digits == "split":
        t = re.sub(r"([A-Za-z])([0-9])", r"\1 \2", t)
        t = re.sub(r"([0-9])([A-Za-z])", r"\1 \2", t)
    return t.replace("_", " ")


def words(s, keep_underscore, min_len):
    pat = r"[A-Za-z0-9_]+" if keep_underscore else r"[A-Za-z0-9]+"
    return [w.lower() for w in re.findall(pat, s) if len(w) >= min_len]


def streams(s, o):
    if o["mode"] == "raw":
        return [words(s, False, o["minLen"])]
    if o["mode"] == "underscore":
        return [words(s, True, o["minLen"])]
    split = words(split_ids(s, o["acronyms"], o["digits"]), False, o["minLen"])
    return [split] if o["mode"] == "split" else [words(s, False, o["minLen"]), split]


def has_phrase(tokens, ph):
    return bool(ph) and any(tokens[i:i + len(ph)] == ph for i in range(len(tokens) - len(ph) + 1))


def search(o):
    q = dict(o, query=str(o.get("query", "")).strip())
    if not q["query"] or len(q["query"]) > 80:
        raise ValueError("Query must be 1 to 80 characters")
    if q["mode"] not in ("raw", "underscore", "split", "dual") or q["match"] not in ("phrase", "all", "any"):
        raise ValueError("Unknown index mode or match rule")
    if q["acronyms"] not in ("keep", "split") or q["digits"] not in ("keep", "split"):
        raise ValueError("Acronym and digit options must be keep or split")
    if not (1 <= q["minLen"] <= 5 and 1 <= q["topK"] <= 8):
        raise ValueError("minLen must be 1-5 and topK 1-8")
    relevant = {s.strip() for s in q.get("relevant", "").split(",") if s.strip()}
    qs_all = streams(q["query"], q)
    scored = []
    for doc_id, text in CORPUS:
        ds = streams(text, q)
        flat = [t for s in ds for t in s]
        hit, matched = False, set()
        for qs in qs_all:
            present = [t for t in qs if t in flat]
            matched.update(present)
            if q["match"] == "phrase":
                ok = any(has_phrase(d, qs) for d in ds)
            elif q["match"] == "all":
                ok = bool(qs) and len(present) == len(qs)
            else:
                ok = bool(present)
            hit = hit or ok
        score = sum(flat.count(t) for t in matched)
        scored.append((doc_id, hit, score))
    ranked = sorted((s for s in scored if s[1]), key=lambda s: (-s[2], s[0]))
    returned = [s[0] for s in ranked[:q["topK"]]]
    found = len([d for d in returned if d in relevant])
    pct = lambda n, d: "0.0%" if d == 0 else f"{((2000 * n + d) // (2 * d)) / 10:.1f}%"
    return {"queryTokens": " | ".join(" ".join(s) for s in qs_all), "returned": sorted(returned),
            "relevantFound": found, "relevantTotal": len(relevant), "recall": pct(found, len(relevant)),
            "precision": pct(found, len(returned)), "missed": sorted(relevant - set(returned))}


def load_fixtures():
    return json.loads((HERE / "fixtures.json").read_text(encoding="utf-8"))


def summary():
    return {"sqlite": sqlite3.sqlite_version, "probe": probe(),
            "model": {name: search(p) for name, p in load_fixtures().items()}}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--write", action="store_true", help="refresh expected.json")
    a = ap.parse_args(argv)
    s = summary()
    if a.write:
        (HERE / "expected.json").write_text(json.dumps(s, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(s, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
