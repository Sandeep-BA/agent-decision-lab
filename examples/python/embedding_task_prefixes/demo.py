"""Print the recorded comparison. Author: Sandeep Belgavi."""
import json
from pathlib import Path
from metrics import hit_at_1, mrr

if __name__ == "__main__":
    rec = json.loads(Path(__file__).with_name("recorded-output.json").read_text())
    for name, block in (("12 passages", rec["twelve_passages"]), ("24 passages", rec["twenty_four_passages"])):
        for config, r in block.items():
            print(f"{name:12} {config:24} hit@1={hit_at_1(r['ranks']):2}/12 mrr={mrr(r['ranks'])}")
    print("score shift:", rec["score_shift"])
