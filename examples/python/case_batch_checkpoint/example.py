"""Measure what a crash mid-chunk re-does, with and without item keys, for three chunk sizes. Author: Sandeep Belgavi."""
import json
import batch

KEYS = ('attempts', 'model_calls', 'redone_model_calls', 'tags_applied', 'cases_tagged_twice', 'duplicates_prevented_by_key', 'skipped')

if __name__ == '__main__':
    out = {}
    for chunk in (10, 50, 200):
        for keyed in (True, False):
            r = batch.run_to_completion(500, chunk, crash_points=(263,), keyed=keyed)
            out[f'crash after 263 items, chunk={chunk}, keyed={keyed}'] = {k: r[k] for k in KEYS}
    r = batch.run_to_completion(500, 50)
    out['no crash, chunk=50'] = {k: r[k] for k in KEYS}
    try:
        batch.run_to_completion(500, 50, skip_limit=3)
    except batch.SkipLimitExceeded as e:
        out['skip_limit=3'] = str(e)
    print(json.dumps(out, indent=2))
