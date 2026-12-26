"""Combine the verdicts of several guards into one decision. Offline model. Author: Sandeep Belgavi.

A guard returns allow, deny, not_applicable, abstain, error or timeout. Four rules are compared.
"""
import itertools
import json
import sys

VERDICTS = ("allow", "deny", "not_applicable", "abstain", "error", "timeout")
RULES = ("any_allow", "no_deny", "all_allow", "typed")
# Guard name, required for a refund?
GUARDS = (("policy", True), ("limit", True), ("fraud", True), ("language", False))


def combine(verdicts, rule="typed", guards=GUARDS):
    if rule not in RULES:
        raise ValueError("unknown rule")
    if len(verdicts) != len(guards) or any(v not in VERDICTS for v in verdicts):
        raise ValueError("one known verdict per guard is needed")
    if rule == "any_allow":
        return ("run", "one guard allowed") if "allow" in verdicts else ("block", "no guard allowed")
    if rule == "no_deny":
        return ("block", "a guard denied") if "deny" in verdicts else ("run", "no guard denied")
    if rule == "all_allow":
        return ("run", "every guard allowed") if all(v == "allow" for v in verdicts) else ("block", "a guard did not allow")
    named = [(name, need, v) for (name, need), v in zip(guards, verdicts)]
    denied = [n for n, _, v in named if v == "deny"]
    if denied:
        return "block", "denied by " + ", ".join(denied)
    silent = [f"{n} {v}" for n, need, v in named if need and v in ("error", "timeout")]
    if silent:
        return "retry_later", "no answer: " + ", ".join(silent)
    unsure = [f"{n} abstained" for n, _, v in named if v == "abstain"]
    if unsure:
        return "ask_person", ", ".join(unsure)
    if not any(v == "allow" for _, need, v in named if need):
        return "ask_person", "no required guard covered this action"
    return "run", "required guards allowed or did not apply"


SCENARIOS = {
    "all guards allow": ("allow", "allow", "allow", "allow"),
    "limit guard denies": ("allow", "deny", "allow", "allow"),
    "fraud guard times out": ("allow", "allow", "timeout", "allow"),
    "language guard fails": ("allow", "allow", "allow", "error"),
    "fraud guard abstains": ("allow", "allow", "abstain", "allow"),
    "limit guard does not apply": ("allow", "not_applicable", "allow", "allow"),
    "no guard applies": ("not_applicable",) * 4,
    "every guard times out": ("timeout",) * 4,
}


def survey():
    """All 6^4 combinations: how often each rule runs the action although something was missing."""
    out = {}
    combos = list(itertools.product(VERDICTS, repeat=len(GUARDS)))
    required = [i for i, (_, need) in enumerate(GUARDS) if need]
    for rule in RULES:
        runs = [v for v in combos if combine(v, rule)[0] == "run"]
        out[rule] = {
            "run": len(runs),
            "run with a deny": sum("deny" in v for v in runs),
            "run with a silent required guard": sum(any(v[i] in ("error", "timeout") for i in required) for v in runs),
            "run with no allow from a required guard": sum(not any(v[i] == "allow" for i in required) for v in runs),
        }
    return len(combos), out


def main():
    if "--json" in sys.argv:
        print(json.dumps({"scenarios": {k: {r: combine(v, r) for r in RULES} for k, v in SCENARIOS.items()}, "survey": survey()}, indent=1))
        return
    for name, verdicts in SCENARIOS.items():
        print(f"{name:27}", " | ".join(f"{r}: {combine(verdicts, r)[0]}" for r in RULES), "|", combine(verdicts)[1])
    total, table = survey()
    print("all", total, "combinations")
    for rule, row in table.items():
        print(f"{rule:10}", row)


if __name__ == "__main__":
    main()
