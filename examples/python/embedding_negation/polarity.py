"""Use similarity to find the subject and a stored field to decide yes or no. Author: Sandeep Belgavi."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
# A rule is a record. The sentence is for people; the field "allowed" is for code.
RULES = [
    {"item": "signed copies", "action": "refund", "allowed": False, "text": "Signed copies cannot be refunded."},
    {"item": "boxed sets", "action": "refund", "allowed": True, "text": "Boxed sets can be refunded."},
    {"item": "magazines", "action": "refund", "allowed": False, "text": "Magazines cannot be refunded."},
    {"item": "boxed sets", "action": "gift wrap", "allowed": True, "text": "Boxed sets can be gift wrapped."},
]


def answer(item, action, rules=RULES):
    """Return (yes, no, conflict or unknown, evidence). Similarity is not involved."""
    found = [r for r in rules if r["item"] == item and r["action"] == action]
    values = {r["allowed"] for r in found}
    verdict = "unknown" if not values else "conflict" if len(values) == 2 else "yes" if True in values else "no"
    return verdict, [r["text"] for r in found]


def listing(action, allowed, rules=RULES):
    """A question such as 'which items cannot be refunded' is a filter, not a search."""
    return sorted(r["item"] for r in rules if r["action"] == action and r["allowed"] is allowed)


def summary(doc):
    """Counts and ranges from a recorded probe run."""
    out = {}
    for model, rows in doc["results"].items():
        gaps = [abs(r[q][0] - r[q][1]) for r in rows for q in ("pos_query", "neg_query")]
        out[model] = {
            "topics": len(rows),
            "opposite": [min(r["opposite"] for r in rows), max(r["opposite"] for r in rows)],
            "paraphrase": [min(r["paraphrase"] for r in rows), max(r["paraphrase"] for r in rows)],
            "closest other topic": max(r["other_topics"] for r in rows),
            "opposite closer than paraphrase": sum(r["opposite"] > r["paraphrase"] for r in rows),
            "can-query puts the right one first": sum(r["pos_ok"] for r in rows),
            "cannot-query puts the right one first": sum(r["neg_ok"] for r in rows),
            "both in the top two": [sum(r["pair_top2_pos"] for r in rows), sum(r["pair_top2_neg"] for r in rows)],
            "score gap inside a pair": [round(min(gaps), 3), round(max(gaps), 3)],
        }
    return out


def main():
    for model, row in summary(json.loads((HERE / "measured_ollama.json").read_text(encoding="utf-8"))).items():
        print(model)
        for k, v in row.items():
            print("  ", k, v)
    print("signed copies, refund:", *answer("signed copies", "refund"))
    print("atlases, refund:", *answer("atlases", "refund"))
    print("cannot be refunded:", listing("refund", False))


if __name__ == "__main__":
    main()
