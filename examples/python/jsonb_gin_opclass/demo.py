"""Print which index serves each query shape. Author: Sandeep Belgavi.

python demo.py                       recorded plans, no database needed
python demo.py --live "DSN"          builds scratch tables opc_ops and opc_path in that database, then drops them
"""
import json, sys
from pathlib import Path
from opclass_check import check_live, summarize

RECORDED = json.loads((Path(__file__).parent / "recorded-plans.json").read_text(encoding="utf-8"))

if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--live":
        print(json.dumps(summarize(check_live(sys.argv[2])), indent=2))
    else:
        print(json.dumps(summarize(RECORDED["result"]), indent=2))
