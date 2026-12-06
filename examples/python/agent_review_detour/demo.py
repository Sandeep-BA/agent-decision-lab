"""Print the scenarios used in the article. Author: Sandeep Belgavi."""
import json
from dataclasses import replace
from detour import Config, simulate

BASE = Config()
SCENARIOS = {"default": BASE, "hold": replace(BASE, timeout_policy="hold"), "every_decision": replace(BASE, entry="all"),
             "every_decision_hold": replace(BASE, entry="all", timeout_policy="hold"),
             "every_decision_10": replace(BASE, entry="all", throughput=10), "exit_after_3": replace(BASE, exit_streak=3),
             "detour_off": replace(BASE, detour=False)}
RESULTS = {name: {k: v for k, v in simulate(cfg).items() if k != "trace"} for name, cfg in SCENARIOS.items()}

if __name__ == "__main__":
    print(json.dumps(RESULTS, indent=2))
