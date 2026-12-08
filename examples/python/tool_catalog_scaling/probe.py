"""Live run: ask a local Ollama model to pick one tool from catalogs of 6, 24 and 60 tools.
Author: Sandeep Belgavi.

Usage: python probe.py http://127.0.0.1:11434 qwen2.5:1.5b "Ollama 0.40.18" > recorded-run.json
Only call servers you are allowed to call. Standard library only.
"""
import json, sys, time, urllib.request
from catalog import REQUESTS, SIZES, catalog

SYSTEM = ("You are the help-desk assistant for Belgavi's Book Store. "
          "Call exactly one tool that does what the customer asks.")

def ask(base, model, tools, text, num_ctx):
    body = {'model': model, 'stream': False, 'tools': tools,
            'messages': [{'role': 'system', 'content': SYSTEM}, {'role': 'user', 'content': text}],
            'options': {'temperature': 0, 'seed': 7, 'num_ctx': num_ctx}}
    req = urllib.request.Request(base.rstrip('/') + '/api/chat', json.dumps(body).encode(), {'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=600) as r:
        out = json.load(r)
    calls = out.get('message', {}).get('tool_calls') or []
    return {'chosen': calls[0]['function']['name'] if calls else None, 'calls': len(calls),
            'prompt_tokens': out.get('prompt_eval_count'), 'total_ms': round(out.get('total_duration', 0) / 1e6)}

def main(base, model, server, num_ctx=16384):
    rows = []
    for size in SIZES:
        tools = catalog(size)
        for text, gold in REQUESTS:
            r = ask(base, model, tools, text, num_ctx)
            rows.append({'size': size, 'request': text, 'gold': gold, **r})
            print(size, gold, '->', r['chosen'], file=sys.stderr)
    return {'server': server, 'model': model, 'num_ctx': num_ctx, 'live': True,
            'recorded_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
            'options': {'temperature': 0, 'seed': 7}, 'rows': rows}

if __name__ == '__main__':
    print(json.dumps(main(sys.argv[1], sys.argv[2], sys.argv[3]), indent=1))
