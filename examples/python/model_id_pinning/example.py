"""Record the model each response reports and refuse eval comparisons across different ones.
Author: Sandeep Belgavi.

The fixtures are synthetic response bodies shaped like three provider APIs:
- OpenAI Chat Completions: top-level "model" (the model used) and "system_fingerprint"
- Anthropic Messages:      top-level "model"
- Gemini generateContent:  top-level "modelVersion"
No provider is called. The model names in the fixtures are placeholders, not real releases.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIELDS = {'openai': ('model', 'system_fingerprint'), 'anthropic': ('model', None), 'gemini': ('modelVersion', None)}


def resolved(provider, body):
    """Return (resolved model, backend fingerprint or None). Raise if the field is missing."""
    if provider not in FIELDS:
        raise ValueError(f'unknown provider {provider}')
    model_field, fp_field = FIELDS[provider]
    if not body.get(model_field):
        raise ValueError(f'{provider} response has no {model_field}; cannot record what served it')
    return body[model_field], (body.get(fp_field) if fp_field else None)


def record(run_id, provider, requested, bodies):
    """Summarise one eval run: what was requested, and every model that actually answered."""
    seen, fps = {}, set()
    for b in bodies:
        m, fp = resolved(provider, b)
        seen[m] = seen.get(m, 0) + 1
        if fp:
            fps.add(fp)
    return {'run': run_id, 'provider': provider, 'requested': requested, 'served': seen,
            'fingerprints': sorted(fps), 'pinned': requested in seen and len(seen) == 1}


def comparable(a, b):
    """Two runs may be compared only if each was served by exactly one model and it is the same one."""
    reasons = []
    for r in (a, b):
        if len(r['served']) != 1:
            reasons.append(f'{r["run"]} was served by {len(r["served"])} models: {sorted(r["served"])}')
    if not reasons and set(a['served']) != set(b['served']):
        reasons.append(f'served models differ: {sorted(a["served"])[0]} vs {sorted(b["served"])[0]}')
    if not reasons and a['fingerprints'] and b['fingerprints'] and a['fingerprints'] != b['fingerprints']:
        reasons.append('same model, different backend fingerprint: compare with care')
        return {'comparable': 'with caution', 'reasons': reasons}
    return {'comparable': 'yes' if not reasons else 'no', 'reasons': reasons}


def load():
    return json.loads((HERE / 'fixtures.json').read_text(encoding='utf-8'))


def main():
    fx = load()
    runs = {k: record(k, v['provider'], v['requested'], v['responses']) for k, v in fx['runs'].items()}
    pairs = {f'{a} vs {b}': comparable(runs[a], runs[b]) for a, b in fx['comparisons']}
    return {'runs': runs, 'comparisons': pairs}


if __name__ == '__main__':
    print(json.dumps(main(), indent=1))
