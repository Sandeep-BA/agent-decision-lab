"""Normalize the three synthetic messages and print the canonical cases. Author: Sandeep Belgavi."""
import json
from fixtures import ACCOUNTS, MESSAGES
from normalizer import as_dict, may_use_order_tools, naive_last_order, normalize

RESULTS = []
for case_id, transport, ctype, raw in MESSAGES:
    case = normalize(transport, ctype, raw, case_id, ACCOUNTS)
    RESULTS.append({"case": as_dict(case), "order_tools_allowed": may_use_order_tools(case), "naive_last_order": naive_last_order(raw)})

if __name__ == "__main__":
    print(json.dumps(RESULTS, indent=2))
