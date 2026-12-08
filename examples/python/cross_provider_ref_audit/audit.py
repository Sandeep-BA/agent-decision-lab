"""Find Traefik cross-provider references that change behaviour when crossProviderNamespaces is [].

Author: Sandeep Belgavi. Offline. Before Traefik v3.8.1, v3.7.21 and v2.11.65 (pull request 14384), an
empty `crossProviderNamespaces` list decoded to nil and allowed every namespace. After the fix it rejects
every Kubernetes resource that declares a cross-provider reference (a name with an `@provider` suffix).
Unset still allows all; a non-empty list allows only the listed namespaces.

Input: a JSON export of resources you build from the cluster, each with namespace, kind, name and the
service or middleware names it references. See README.md for the fields.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path


def allowed(option, namespace: str, fixed: bool) -> bool:
    if option is None:
        return True
    if option == [] and not fixed:
        return True
    return namespace in option


def audit(resources: list[dict], option, fixed: bool) -> list[dict]:
    rows = []
    for r in resources:
        for ref in r["refs"]:
            if "@" in ref:
                rows.append({"namespace": r["namespace"], "name": r["name"],
                             "ref": ref, "allowed": allowed(option, r["namespace"], fixed)})
    return rows


def upgrade_breaks(resources: list[dict], option) -> list[dict]:
    """References allowed before the fix and rejected after it, under the same option value."""
    before = audit(resources, option, fixed=False)
    after = audit(resources, option, fixed=True)
    return [{**b, "kind": next(r["kind"] for r in resources if r["name"] == b["name"] and r["namespace"] == b["namespace"])}
            for b, a in zip(before, after) if b["allowed"] and not a["allowed"]]


def main(argv: list[str]) -> int:
    path = Path(argv[1]) if len(argv) > 1 else Path(__file__).with_name("resources.json")
    data = json.loads(path.read_text(encoding="utf-8"))
    report = {}
    for label, option in data["options"].items():
        report[label] = {
            "option": option,
            "breaks_on_upgrade": upgrade_breaks(data["resources"], option),
            "rejected_after_fix": [f"{r['namespace']}/{r['name']} -> {r['ref']}"
                                   for r in audit(data["resources"], option, fixed=True) if not r["allowed"]],
        }
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
