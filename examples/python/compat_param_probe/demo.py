"""Run the probes against a server, or print the recorded matrix. Author: Sandeep Belgavi.

python demo.py                                     prints the recorded run (no network)
python demo.py --live BASE_URL MODEL VERSION       probes a server you are allowed to call
"""
import json, sys
from pathlib import Path
from probe import http_post, run_all

RECORDED = json.loads((Path(__file__).parent / "recorded-run.json").read_text(encoding="utf-8"))

if __name__ == "__main__":
    if len(sys.argv) == 5 and sys.argv[1] == "--live":
        print(json.dumps(run_all(http_post(sys.argv[2], sys.argv[3]), sys.argv[4], "live"), indent=2))
    else:
        print(json.dumps(RECORDED, indent=2))
