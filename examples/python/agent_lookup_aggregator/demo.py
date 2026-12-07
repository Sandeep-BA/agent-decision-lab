"""Print the scenarios used in the article and lab. Author: Sandeep Belgavi."""
import json
from dataclasses import replace
from aggregator import Config, simulate

BASE = Config()
SCENARIOS = {
    "default": BASE,
    "discard_late": replace(BASE, late="discard"),
    "primary_2000": replace(BASE, conflict="primary", deadline_ms=2000),
    "quorum_2000": replace(BASE, conflict="quorum", deadline_ms=2000),
    "fraud_hold_all_3000": replace(BASE, fraud="hold", rule="all", deadline_ms=3000),
    "fraud_hold_no_early_stop": replace(BASE, fraud="hold", rule="all", deadline_ms=3000, early_stop=False),
    "all_3000": replace(BASE, rule="all", deadline_ms=3000),
}
RESULTS = {name: {k: v for k, v in simulate(cfg).items() if k not in ("trace", "versions")} for name, cfg in SCENARIOS.items()}

if __name__ == "__main__":
    print(json.dumps(RESULTS, indent=2))
