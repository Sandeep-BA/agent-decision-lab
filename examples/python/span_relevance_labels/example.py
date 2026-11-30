"""Build the eval set on one chunking, then rechunk and compare the three ways of scoring it. Author: Sandeep Belgavi."""
import json
import spans as S

if __name__ == '__main__':
    labels = S.span_labels()
    v1 = S.chunk(400, 0)
    frozen = S.id_labels(v1, labels)  # what an id-labelled eval set would have stored
    out = {}
    for name, (size, overlap) in {'v1 400/0 (labels built here)': (400, 0), 'v2 200/40': (200, 40), 'v3 120/0': (120, 0), 'v4 600/100': (600, 100)}.items():
        summary, per = S.evaluate(S.chunk(size, overlap), labels, frozen)
        out[name] = {'chunks': len(S.chunk(size, overlap)), **summary,
                     'questions_where_id_and_span_disagree': [p['question'] for p in per if p['frozen_ids'] != p['span_contains']]}
    print(json.dumps(out, indent=2))
