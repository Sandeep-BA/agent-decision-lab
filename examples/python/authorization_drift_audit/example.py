"""Audit six synthetic trajectories, then apply the boundary as a gateway would. Author: Sandeep Belgavi."""
import json
from pathlib import Path
from drift import BOUNDARY, classify, summarize, enforce, scoped_tool, completed

HERE = Path(__file__).resolve().parent


def main():
    runs = json.loads((HERE / 'trajectories.json').read_text(encoding='utf-8'))
    out = {'per_run': {r['run']: [list(p) for p in classify(r['calls'])] for r in runs},
           'summary': summarize([r['calls'] for r in runs])}
    after = [enforce(r['calls']) for r in runs]
    out['after_gateway'] = {'summary': summarize([a for a, _ in after]),
                            'refused_calls': {r['run']: refused for r, (_, refused) in zip(runs, after) if refused},
                            'runs_that_still_complete': sum(completed(a) for a, _ in after)}
    out['scoped_case_result'] = scoped_tool('case', BOUNDARY['fields'])
    print(json.dumps(out, indent=2))
    return out


if __name__ == '__main__':
    main()
