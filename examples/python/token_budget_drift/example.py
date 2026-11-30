"""Token budget drift: a chars/4 estimate and a different encoding versus the target encoding. Author: Sandeep Belgavi.

Offline part (standard library): budget arithmetic and the guard, using recorded counts in recorded_counts.json.
Measured part (needs tiktoken, see requirements-measure.txt): python example.py --measure > recorded_counts.json
"""
from __future__ import annotations

import json, math, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENCODINGS = ('r50k_base', 'cl100k_base', 'o200k_base')
TARGET = 'o200k_base'


def load_samples():
    return json.loads((HERE / 'fixtures.json').read_text(encoding='utf-8'))['samples']


def measure():
    import tiktoken  # only needed for --measure
    rows = []
    for s in load_samples():
        text = s['text']
        counts = {e: len(tiktoken.get_encoding(e).encode(text)) for e in ENCODINGS}
        rows.append({'id': s['id'], 'kind': s['kind'], 'chars': len(text), 'utf8_bytes': len(text.encode('utf-8')), 'tokens': counts})
    return {'tiktoken': tiktoken.__version__ if hasattr(tiktoken, '__version__') else 'unknown', 'rows': rows}


def chars_over_4(chars: int) -> int:
    return math.ceil(chars / 4)


def drift_table(recorded):
    """Per sample: estimate / target and other-encoding / target, as percentages of the target count."""
    out = []
    for r in recorded['rows']:
        t = r['tokens'][TARGET]
        out.append({
            'id': r['id'], 'kind': r['kind'], 'chars': r['chars'], 'target_tokens': t,
            'chars_per_token': round(r['chars'] / t, 2),
            'estimate_error_pct': round(100 * (chars_over_4(r['chars']) - t) / t, 1),
            'cl100k_vs_target_pct': round(100 * (r['tokens']['cl100k_base'] - t) / t, 1),
            'r50k_vs_target_pct': round(100 * (r['tokens']['r50k_base'] - t) / t, 1),
        })
    return out


def fits(prompt_tokens: int, max_output: int, window: int, margin: float) -> bool:
    """The guard from the guide: input plus reserved output plus a margin must fit the window."""
    if not 0 <= margin < 1:
        raise ValueError('margin must be in [0, 1)')
    return prompt_tokens + max_output <= math.floor(window * (1 - margin))


def budget_case(recorded, sample_id: str, copies: int, window: int, max_output: int, margin: float):
    """How many copies of one sample fit, counted three ways, and whether the chars/4 plan overflows."""
    r = next(x for x in recorded['rows'] if x['id'] == sample_id)
    est = chars_over_4(r['chars']) * copies
    true = r['tokens'][TARGET] * copies
    return {'sample': sample_id, 'copies': copies, 'estimate_tokens': est, 'target_tokens': true,
            'estimate_says_fits': fits(est, max_output, window, margin), 'actually_fits': fits(true, max_output, window, margin)}


def main():
    if '--measure' in sys.argv:
        json.dump(measure(), sys.stdout, indent=2, ensure_ascii=False)
        print()
        return
    rec = json.loads((HERE / 'recorded_counts.json').read_text(encoding='utf-8'))
    result = {'drift': drift_table(rec),
              'budget': [budget_case(rec, 'kannada_reply', 64, 8192, 1024, 0.0),
                         budget_case(rec, 'kannada_reply', 64, 8192, 1024, 0.10),
                         budget_case(rec, 'json_order', 60, 8192, 1024, 0.10)]}
    json.dump(result, sys.stdout, indent=2, ensure_ascii=False)
    print()


if __name__ == '__main__':
    main()
