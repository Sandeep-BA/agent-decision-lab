"""Scenarios used in the article. Author: Sandeep Belgavi."""
import json
from watchdog import simulate

RESULT = {"default_2_4_2": simulate(), "fixed_2_4_3": simulate(version="2.4.3"), "gap_400ms": simulate(gap_ms=400),
          "timeout_off": simulate(timeout_s=0), "small_image": simulate(layers="small")}

if __name__ == "__main__":
    print(json.dumps(RESULT, indent=2))
