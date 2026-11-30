"""Which wins inside Monty: a builtin or a host function of the same name? Author: Sandeep Belgavi. Offline, synthetic.
Requires: pip install pydantic-monty==1.6.0 (see requirements-probe.txt). No model and no network call.
Also records CPython's own order (module globals shadow builtins) for comparison.
"""
import json, sys
from importlib.metadata import version
import pydantic_monty as pm

calls = []


def host_list(*a, **k):
    calls.append(('list', a, k)); return ['CASE-4101', 'CASE-4102']


def host_fetch(*a, **k):
    calls.append(('fetch', a, k)); return {'case': 'CASE-4101', 'status': 'open'}


HOST = {'list': host_list, 'fetch': host_fetch, 'len': lambda *a: calls.append(('len', a, {})) or 99}



results = {'pydantic_monty': version('pydantic-monty'), 'python': sys.version.split()[0], 'monty': [], 'cpython': {}}
with pm.Monty() as pool:
    for code in ('list()', 'fetch()', 'len([1, 2])', 'list(range(3))'):
        calls.clear()
        with pool.checkout() as s:
            try:
                r = s.feed_run(code, external_lookup=HOST)
                out = getattr(r, 'output', r)
                results['monty'].append({'code': code, 'result': repr(out), 'host_calls': [c[0] for c in calls]})
            except Exception as e:
                results['monty'].append({'code': code, 'error': f'{type(e).__name__}: {e}'[:200], 'host_calls': [c[0] for c in calls]})

ns = {'list': host_list, 'fetch': host_fetch}
calls.clear()
results['cpython'] = {'list() with host list in globals': repr(eval('list()', ns)), 'host_calls': [c[0] for c in calls]}
print(json.dumps(results, indent=1))
