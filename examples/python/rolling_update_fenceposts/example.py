"""Resolve Kubernetes rolling update maxSurge and maxUnavailable the way the deployment controller does.

Author: Sandeep Belgavi. Original teaching example: a Python transcription, for exploring values, of the
rules in ResolveFenceposts (pkg/controller/deployment/util/deployment_util.go) and of the API validation
rule for both settings. It is not the controller's code. Standard library only; no cluster is contacted.
"""
import argparse
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).parent


def resolve(value, replicas, round_up):
    """An int is used as is; a percentage is scaled by replicas and rounded."""
    if isinstance(value, int):
        return value
    exact = int(value.rstrip("%")) * replicas / 100
    return math.ceil(exact) if round_up else math.floor(exact)


def validate(max_surge, max_unavailable):
    """The API rejects both written as zero (0 or 0%); a percentage that only rounds to zero passes."""
    zero = lambda v: (v == 0) if isinstance(v, int) else int(v.rstrip("%")) == 0
    if zero(max_surge) and zero(max_unavailable):
        raise ValueError("maxUnavailable may not be 0 when maxSurge is 0")


def fenceposts(replicas, max_surge="25%", max_unavailable="25%"):
    validate(max_surge, max_unavailable)
    surge = resolve(max_surge, replicas, round_up=True)
    unavailable = resolve(max_unavailable, replicas, round_up=False)
    forced = surge == 0 and unavailable == 0
    if forced:
        unavailable = 1  # the controller's guard: otherwise the rollout could never progress
    return {"replicas": replicas, "maxSurge": max_surge, "maxUnavailable": max_unavailable,
            "surge": surge, "unavailable": unavailable, "forced": forced,
            "maxPods": replicas + surge, "minAvailable": replicas - unavailable,
            "surgeOnly": unavailable == 0}


def load_fixtures():
    return json.loads((HERE / "fixtures.json").read_text(encoding="utf-8"))


def summary():
    return [fenceposts(f["replicas"], f["maxSurge"], f["maxUnavailable"]) | {"service": f["service"]} for f in load_fixtures()]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--replicas", type=int)
    ap.add_argument("--max-surge", default="25%")
    ap.add_argument("--max-unavailable", default="25%")
    ap.add_argument("--write", action="store_true", help="refresh expected.json")
    a = ap.parse_args(argv)
    parse = lambda v: v if v.endswith("%") else int(v)
    if a.replicas is not None:
        print(json.dumps(fenceposts(a.replicas, parse(a.max_surge), parse(a.max_unavailable)), indent=2))
        return 0
    s = summary()
    if a.write:
        (HERE / "expected.json").write_text(json.dumps(s, indent=2) + "\n", encoding="utf-8", newline="\n")
    for r in s:
        print(f"{r['service']:18} replicas={r['replicas']:<3} surge={r['surge']} unavailable={r['unavailable']}"
              f"{' (forced)' if r['forced'] else ''} pods<={r['maxPods']} available>={r['minAvailable']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
