"""Coverage for the article example. Author: Sandeep Belgavi."""
import json
from coverage import spans, uncovered

FACTS = {"F1": 40, "F2": 300, "F3": 520, "F4": 760, "F5": 1010, "F6": 1290}


def report(**kw):
    usable, s = spans(1400, **kw)
    missing, covered = uncovered(1400, s)
    return {"settings": kw, "usable": usable, "chunks": [c[:3] for c in s], "uncovered_tokens": missing,
            "uncovered_percent": round(100 * missing / 1400, 1), "unreachable": [f for f, at in FACTS.items() if not covered[at]]}


if __name__ == "__main__":
    print(json.dumps([report(chunk=400, overlap=50, limit=256, prefix=8, special=2),
                      report(chunk=240, overlap=40, limit=256, prefix=8, special=2)], indent=1))
