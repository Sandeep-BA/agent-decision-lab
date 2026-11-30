"""Live probe: how a small local embedding model scores identifiers. Author: Sandeep Belgavi.
Needs a local Ollama server with all-minilm pulled. Usage: python live_probe.py > recorded_live_output.json"""
import json, math, urllib.request

MODEL = 'all-minilm'


def embed(texts):
    req = urllib.request.Request('http://127.0.0.1:11434/api/embed', data=json.dumps({'model': MODEL, 'input': texts}).encode(),
                                 headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read())['embeddings']


def cos(a, b):
    return sum(x * y for x, y in zip(a, b)) / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))


pairs = [('978-0-13-468599-1', '978-0-13-468598-4'), ('978-0-13-468599-1', '978-1-49-207800-5'),
         ('CASE-1042', 'CASE-1043'), ('CASE-1042', 'CASE-2401'), ('CASE-1042', 'CASE-9917'),
         ('order 55012', 'order 55021'), ('refund request', 'return request'), ('refund request', 'shipping delay')]
flat = sorted({t for p in pairs for t in p})
vec = dict(zip(flat, embed(flat)))
pair_scores = [{'a': a, 'b': b, 'cosine': round(cos(vec[a], vec[b]), 4)} for a, b in pairs]

# A synthetic help-desk index: same template, different case numbers and books
cases = [('CASE-1042', 'Jenya', '978-0-13-468599-1', 'damaged cover'), ('CASE-1043', 'Tanishka', '978-0-13-468598-4', 'wrong edition'),
         ('CASE-1024', 'Geetha', '978-1-49-207800-5', 'late delivery'), ('CASE-1402', 'Dinky', '978-0-59-651798-4', 'missing pages'),
         ('CASE-2041', 'Hansini', '978-0-13-235088-4', 'duplicate charge'), ('CASE-1044', 'Jenya', '978-0-13-468597-7', 'damaged cover'),
         ('CASE-1049', 'Geetha', '978-0-13-468596-0', 'refund pending'), ('CASE-4012', 'Tanishka', '978-1-49-207801-2', 'late delivery')]
docs = [f'{c}: customer {n} reports {issue} on book ISBN {isbn}. Return approved, refund to original payment.' for c, n, isbn, issue in cases]
queries = [(f'What is the status of {c}?', i) for i, (c, _, _, _) in enumerate(cases)] + \
          [(f'Which case is about ISBN {isbn}?', i) for i, (_, _, isbn, _) in enumerate(cases)]
dv = embed(docs)
qv = embed([q for q, _ in queries])
rows = []
for (q, want), v in zip(queries, qv):
    ranked = sorted(range(len(docs)), key=lambda j: -cos(v, dv[j]))
    rows.append({'query': q, 'expected': cases[want][0], 'top1': cases[ranked[0]][0], 'rank_of_expected': ranked.index(want) + 1,
                 'top1_score': round(cos(v, dv[ranked[0]]), 4), 'expected_score': round(cos(v, dv[want]), 4)})
case_q = rows[:len(cases)]; isbn_q = rows[len(cases):]
print(json.dumps({'model': MODEL, 'dims': len(dv[0]), 'pairs': pair_scores,
                  'case_queries_top1_correct': sum(r['top1'] == r['expected'] for r in case_q), 'case_queries': len(case_q),
                  'isbn_queries_top1_correct': sum(r['top1'] == r['expected'] for r in isbn_q), 'isbn_queries': len(isbn_q),
                  'rows': rows}, indent=1))
