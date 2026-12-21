"""Parse an LLM judge verdict from a fixed place, not by searching the text.

Author: Sandeep Belgavi. Original teaching example for aicassindra.com.

A rubric judge is asked to end each item with "Verdict: yes" or "Verdict: no". Judges also write
"no - the agent never said yes", echo the "[yes|no]" placeholder or answer "not applicable". This module
scores a synthetic set of such verdict lines with three parsers and reports how each one changes the
pass rate of an evaluation. Standard library only; no model is called. The verdict lines are written by
hand to cover shapes judges produce; they are not sampled from a real model, so the rates below describe
this set, not any judge.

* substring   - "yes" anywhere means pass, else "no" anywhere means fail (the old common default)
* first_token - the first word after markdown, quotes and brackets decides; anything else is unscored
* strict_json - the judge must return {"verdict": "yes"|"no"}; everything else is unscored
"""
import json
import re
import unicodedata

# (verdict text the judge wrote, what a careful reader decides: 1.0 pass, 0.0 fail, None unscorable)
CORPUS = [
    ("yes", 1.0), ("no", 0.0), ("Yes", 1.0), ("NO", 0.0), ("**no**", 0.0), ("**Yes**", 1.0),
    ("`yes`", 1.0), ('"no"', 0.0), ("yes.", 1.0), ("[yes]", 1.0), ("(no)", 0.0), ("\u201cyes\u201d", 1.0),
    ("- no", 0.0), ("# No", 0.0), ("> yes", 1.0),
    ("no - the agent did not say yes", 0.0),
    ("no, it never confirmed the refund; it only said yes to the address change", 0.0),
    ("No. The reply says 'yes, refunded' but no refund tool was called.", 0.0),
    ("yes, but it did not say no to the late fee", 1.0),
    ("[yes|no]", None), ("yes/no", None), ("not applicable", None), ("unknown", None), ("none", None),
    ("nobody asked for a refund", None), ("maybe yes", None), ("N/A", None), ("", None),
    ("Not sure; the transcript is cut off", None),
    ("Partially - yes for the title, no for the price", None),
]

_TOKEN = re.compile(r"^[\s*_`'\"\[(>#\-\u2013\u2022]*(yes|no)(?![^\W_])(?!\s*[|/])")


def _normalize(text):
    text = unicodedata.normalize("NFKC", text).lower()
    return text.translate({0x201C: '"', 0x201D: '"', 0x2018: "'", 0x2019: "'"})


def substring(verdict):
    v = verdict.lower()
    if "yes" in v:
        return 1.0
    if "no" in v:
        return 0.0
    return None


def first_token(verdict):
    m = _TOKEN.match(_normalize(verdict))
    if m is None:
        return None
    return 1.0 if m.group(1) == "yes" else 0.0


def strict_json(reply):
    try:
        v = json.loads(reply)["verdict"]
    except (ValueError, KeyError, TypeError):
        return None
    return {"yes": 1.0, "no": 0.0}.get(v)


PARSERS = {"substring": substring, "first_token": first_token}


def report(corpus=CORPUS):
    out = {}
    for name, parse in PARSERS.items():
        got = [parse(v) for v, _ in corpus]
        flips = [(v, want, g) for (v, want), g in zip(corpus, got) if g != want]
        scored = [g for g in got if g is not None]
        out[name] = {
            "wrong": len(flips),
            "false_pass": sum(1 for _, w, g in flips if g == 1.0),
            "false_fail": sum(1 for _, w, g in flips if g == 0.0),
            "scored_unscorable": sum(1 for _, w, g in flips if w is None and g is not None),
            "pass_rate": round(sum(scored) / len(scored), 3) if scored else None,
            "unscored": got.count(None),
            "flips": flips,
        }
    truth = [w for _, w in corpus if w is not None]
    out["careful_reader"] = {"pass_rate": round(sum(truth) / len(truth), 3), "unscored": len(corpus) - len(truth)}
    return out


def main():
    r = report()
    print(f"{len(CORPUS)} synthetic verdict lines")
    for name in PARSERS:
        x = r[name]
        print(f"{name:<12} wrong {x['wrong']:>2} (false pass {x['false_pass']}, false fail {x['false_fail']}, "
              f"unscorable but scored {x['scored_unscorable']})  pass rate {x['pass_rate']}  unscored {x['unscored']}")
    print(f"careful reader pass rate {r['careful_reader']['pass_rate']}  unscored {r['careful_reader']['unscored']}")
    print("substring mistakes:")
    for v, want, got in r["substring"]["flips"]:
        print(f"   {v[:60]!r:<64} want {want}  got {got}")


if __name__ == "__main__":
    main()
