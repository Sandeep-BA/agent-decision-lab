"""Compare check order and budget restore modes on the synthetic script; pin the result. Author: Sandeep Belgavi."""
import json

import runtime


def build():
    out = []
    for order in ('approve_first', 'validate_first'):
        for mode in ('carry', 'reset'):
            for restarts in (0, 2):
                out.append(runtime.run(order, mode, 5, restarts))
    return out


if __name__ == '__main__':
    rows = build()
    print(f"{'order':15}{'budget':7}{'restarts':>9}{'requests':>9}{'over':>5}{'prompts':>8}{'invalid':>8}  status")
    for r in rows:
        print(f"{r['order']:15}{r['budget_mode']:7}{r['restarts']:>9}{r['sampling_requests']:>9}{r['over_budget_by']:>5}"
              f"{r['reviewer_prompts']:>8}{r['prompts_for_invalid_args']:>8}  {r['status']}")
    with open('expected.json', 'w', encoding='utf-8', newline='\n') as f:
        json.dump(rows, f, indent=1)
        f.write('\n')
