"""Measure which reads Qdrant 1.21 refuses with require_tenant_filter. Author: Sandeep Belgavi.
Needs a disposable local Qdrant 1.21.0 (QDRANT_URL). Synthetic data only. Usage: python probe.py measured.json
"""
import json, sys, time, urllib.request, urllib.error

import os
BASE = os.environ.get('QDRANT_URL', 'http://127.0.0.1:6391')
C = 'cases'


def call(method, path, body=None):
    req = urllib.request.Request(BASE + path, method=method, data=None if body is None else json.dumps(body).encode(),
                                 headers={'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read() or b'{}')
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b'{}')


def short(res):
    code, body = res
    if code == 200:
        r = body.get('result')
        if isinstance(r, dict) and 'points' in r:
            return code, f"{len(r['points'])} points"
        if isinstance(r, dict) and 'count' in r:
            return code, f"count={r['count']}"
        if isinstance(r, list):
            return code, f"{len(r)} items"
        return code, str(r)[:80]
    return code, (body.get('status') or {}).get('error', str(body))[:160]


for _ in range(60):
    try:
        print('version', call('GET', '/')[1].get('version'))
        break
    except Exception:
        time.sleep(1)

call('DELETE', f'/collections/{C}')
print('create', short(call('PUT', f'/collections/{C}', {'vectors': {'size': 4, 'distance': 'Cosine'}})))
print('index', short(call('PUT', f'/collections/{C}/index?wait=true', {'field_name': 'store_id', 'field_schema': {'type': 'keyword', 'is_tenant': True}})))
pts = []
for i in range(1, 9):
    store = 'store-geetha' if i <= 4 else 'store-jenya'
    pts.append({'id': i, 'vector': [i % 3 + 0.1, (i * 7) % 5 + 0.1, 1.0, 0.5], 'payload': {'store_id': store, 'case': f'CASE-{1200 + i}'}})
print('upsert', short(call('PUT', f'/collections/{C}/points?wait=true', {'points': pts})))
print('strict on', short(call('PATCH', f'/collections/{C}', {'strict_mode_config': {'enabled': True, 'require_tenant_filter': True}})))
print('config', json.dumps(call('GET', f'/collections/{C}')[1]['result']['config'].get('strict_mode_config')))

q = [0.2, 0.3, 1.0, 0.5]
tenant = {'key': 'store_id', 'match': {'value': 'store-geetha'}}
cases = {
    'query, no filter': ('POST', f'/collections/{C}/points/query', {'query': q, 'limit': 3}),
    'query, must match value': ('POST', f'/collections/{C}/points/query', {'query': q, 'limit': 3, 'filter': {'must': [tenant]}}),
    'query, must match any': ('POST', f'/collections/{C}/points/query', {'query': q, 'limit': 3, 'filter': {'must': [{'key': 'store_id', 'match': {'any': ['store-geetha', 'store-jenya']}}]}}),
    'query, should only': ('POST', f'/collections/{C}/points/query', {'query': q, 'limit': 3, 'filter': {'should': [tenant]}}),
    'query, must nested filter': ('POST', f'/collections/{C}/points/query', {'query': q, 'limit': 3, 'filter': {'must': [{'must': [tenant]}]}}),
    'query, must_not other tenant': ('POST', f'/collections/{C}/points/query', {'query': q, 'limit': 3, 'filter': {'must_not': [{'key': 'store_id', 'match': {'value': 'store-jenya'}}]}}),
    'query, must on non-tenant key': ('POST', f'/collections/{C}/points/query', {'query': q, 'limit': 3, 'filter': {'must': [{'key': 'case', 'match': {'value': 'CASE-1201'}}]}}),
    'query, tenant only in prefetch': ('POST', f'/collections/{C}/points/query', {'prefetch': [{'query': q, 'limit': 5, 'filter': {'must': [tenant]}}], 'query': q, 'limit': 3}),
    'scroll, no filter': ('POST', f'/collections/{C}/points/scroll', {'limit': 10}),
    'scroll, tenant': ('POST', f'/collections/{C}/points/scroll', {'limit': 10, 'filter': {'must': [tenant]}}),
    'count, no filter': ('POST', f'/collections/{C}/points/count', {'exact': True}),
    'retrieve by id': ('POST', f'/collections/{C}/points', {'ids': [1, 5]}),
    'facet, no filter': ('POST', f'/collections/{C}/facet', {'key': 'store_id'}),
    'delete by filter (non-tenant)': ('POST', f'/collections/{C}/points/delete?wait=true', {'filter': {'must': [{'key': 'case', 'match': {'value': 'CASE-1208'}}]}}),
}
out = {}
for name, (m, p, b) in cases.items():
    out[name] = short(call(m, p, b))
    print(f'{name:34} -> {out[name]}')
json.dump(out, open(sys.argv[1] if len(sys.argv) > 1 else 'qdrant_probe.json', 'w'), indent=1)
