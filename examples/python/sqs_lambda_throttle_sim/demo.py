"""Run the scenarios from the guide. Author: Sandeep Belgavi."""
import json
import sys
from pathlib import Path

from sim import simulate


def main(argv):
    path = Path(argv[1]) if len(argv) > 1 else Path(__file__).with_name("scenarios.json")
    scenarios = json.loads(path.read_text(encoding="utf-8"))["scenarios"]
    out = {s["name"]: simulate(s["params"]) for s in scenarios}
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
