"""Print the chosen checkpoint for one preset (or all presets) of the retention model. Author: Sandeep Belgavi.

    python run.py                 # every preset, metrics only
    python run.py small_mix       # one preset with its evaluation trace
    python run.py --write         # refresh expected.json
"""
import json, sys
from pathlib import Path
import model as M

HERE = Path(__file__).resolve().parent


def all_metrics():
    return {name: M.choose(M.preset(name))['metrics'] for name in M.PRESETS}


if __name__ == '__main__':
    args = sys.argv[1:]
    if args == ['--write']:
        (HERE / 'expected.json').write_text(json.dumps({'model_version': M.VERSION, 'presets': all_metrics()}, indent=2) + '\n', encoding='utf-8', newline='\n')
        print('expected.json written')
    elif args:
        r = M.choose(M.preset(args[0]))
        print(json.dumps(r['metrics'], indent=2))
        print('\n'.join(r['trace']))
    else:
        print(json.dumps(all_metrics(), indent=2))
