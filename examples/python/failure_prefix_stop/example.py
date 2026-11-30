"""Sweep the early-stop threshold on the synthetic traces and print the operating points. Author: Sandeep Belgavi.

Run: python example.py   (regenerate the traces with python gen_fixtures.py; output is deterministic)
"""
import json
import model

KEEP = ('terminated', 'falsePositives', 'precision', 'tokenSavingsPct')


def sweep():
    out = {}
    for name in model.PRESETS:
        r = model.preset(name)
        out[name] = {'fields': model.PRESETS[name]['fields'], 'metrics': r['metrics'], 'library_top3': [e['pattern'] for e in r['library'][:3]]}
    rec = model.PRESETS['recommended']
    curve = []
    for t in (0.05, 0.1, 0.15, 0.2, 0.3):
        m = model.earlystop(dict(rec['fields'], threshold=t, traces=rec['events']))['metrics']
        curve.append(dict(threshold=t, **{k: m[k] for k in KEEP}))
    out['threshold_curve_K5'] = curve
    return out


if __name__ == '__main__':
    print(json.dumps(sweep(), indent=2))
