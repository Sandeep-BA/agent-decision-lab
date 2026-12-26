"""What three reader policies do when a case service starts sending a status the reader does not know.

Author: Sandeep Belgavi. Standard library only. Usage: python contract.py [--vectors]
"""
import itertools
import json
import sys

KNOWN = ("open", "refund_pending", "refunded", "closed")
POLICIES = ("strict_list", "drop_row", "coerce_default", "preserve_raw")
WRITES = ("full_object", "changed_fields")
CASES = [("CASE-2601", "open"), ("CASE-2602", "refund_pending"), ("CASE-2603", "NEW"),
         ("CASE-2604", "NEW"), ("CASE-2605", "closed"), ("CASE-2606", "open")]
DEFAULTS = {"policy": "coerce_default", "write": "full_object", "new_cases": 2, "known": "no"}
NEW = "awaiting_supplier"


def simulate(policy="coerce_default", write="full_object", new_cases=2, known="no"):
    if policy not in POLICIES or write not in WRITES or known not in ("yes", "no") or new_cases not in (0, 1, 2):
        raise ValueError("unknown setting")
    rows, left = [], new_cases
    for case, status in CASES:
        if status == "NEW":
            status, left = (NEW, left - 1) if left else ("open", left)
        rows.append((case, status))
    vocab = KNOWN + ((NEW,) if known == "yes" else ())
    trace = [f"setup: policy {policy}, write-back {write}, cases with the new status {new_cases}, reader updated: {known}"]
    seen, failed = {}, False
    for case, status in rows:
        if status in vocab:
            seen[case] = status
            trace.append(f"read {case}: {status} is known")
        elif policy == "strict_list":
            failed = True
            trace.append(f"read {case}: {status} fails validation, so the whole list is rejected")
            break
        elif policy == "drop_row":
            trace.append(f"read {case}: {status} fails validation, the row is skipped")
        elif policy == "coerce_default":
            seen[case] = "open"
            trace.append(f"read {case}: {status} is replaced by the default open")
        else:
            seen[case] = "unknown:" + status
            trace.append(f"read {case}: kept as unknown with raw value {status}")
    if failed:
        seen = {}
    # The agent adds a note to every case it was shown as open and escalates what is marked unknown.
    truth, stored = dict(rows), dict(rows)
    noted, wrong_notes, overwritten, escalated = [], 0, 0, []
    for case, status in seen.items():
        if status.startswith("unknown:"):
            escalated.append(case)
            trace.append(f"agent {case}: unknown status, sent to a person")
        elif status == "open":
            noted.append(case)
            wrong_notes += truth[case] != "open"
            detail = "note written"
            if write == "full_object" and stored[case] != status:
                stored[case] = status
                overwritten += 1
                detail += f", and the full-object write replaced {truth[case]} with {status}"
            trace.append(f"agent {case}: treated as open, {detail}")
    hidden = len(rows) - len(seen)
    outcome = ("list rejected, no case visible" if failed else "new status overwritten in the store" if overwritten
               else "agent acted on a wrong status" if wrong_notes else "cases missing from the list" if hidden
               else "unknown cases sent to a person" if escalated else "every case read correctly")
    bad = bool(failed or overwritten or wrong_notes or hidden)
    trace.append(f"result: visible {len(seen)} of {len(rows)}, hidden {hidden}, wrong notes {wrong_notes}, statuses overwritten {overwritten}, escalated {len(escalated)}")
    return {"outcome": outcome, "bad": bad, "visible": len(seen), "hidden": hidden, "noted": len(noted),
            "wrong_notes": wrong_notes, "overwritten": overwritten, "escalated": len(escalated), "trace": trace}


def vectors():
    out = []
    for p, w, n, k in itertools.product(POLICIES, WRITES, (0, 1, 2), ("no", "yes")):
        r = simulate(p, w, n, k)
        out.append([{"policy": p, "write": w, "new_cases": n, "known": k},
                    [r[x] for x in ("outcome", "bad", "visible", "hidden", "noted", "wrong_notes", "overwritten", "escalated")]])
    return out


if __name__ == "__main__":
    if "--vectors" in sys.argv:
        print(json.dumps(vectors()))
    else:
        for p in POLICIES:
            for w in WRITES:
                r = simulate(p, w)
                print(f"{p:15} {w:15} visible {r['visible']}/6  wrong notes {r['wrong_notes']}  overwritten {r['overwritten']}  escalated {r['escalated']}  -> {r['outcome']}")
