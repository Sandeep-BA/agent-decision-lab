"""Pre-upgrade checks for MLflow 3.19.0 that need no MLflow install.

Author: Sandeep Belgavi. Standard library only.
- find_surrogates: strings in a JSON request body with unpaired UTF-16 surrogates. MLflow 3.19.0 rejects
  such bodies with 400 (pull request 28510); 3.18.2 stored a tag value as an empty string and returned 200.
- reads_stack_trace: source lines that read a stack_trace field from scoring responses, which 3.19.0 no
  longer returns (pull request 28261).
"""
import json
import re
import sys
from pathlib import Path

STACK = re.compile(r"""\[\s*['"]stack_trace['"]\s*\]|\.get\(\s*['"]stack_trace['"]|\bstack_trace\b\s*in\b|\.stack_trace\b""")


def _walk(value, path):
    if isinstance(value, str):
        if any(0xD800 <= ord(ch) <= 0xDFFF for ch in value):
            yield path
    elif isinstance(value, dict):
        for k, v in value.items():
            yield from _walk(k, path + ['<key>'])
            yield from _walk(v, path + [k if isinstance(k, str) else str(k)])
    elif isinstance(value, list):
        for i, v in enumerate(value):
            yield from _walk(v, path + [str(i)])


def find_surrogates(raw_body):
    """Return dotted paths of fields whose strings contain lone surrogates."""
    return ['.'.join(p) for p in _walk(json.loads(raw_body), [])]


def reads_stack_trace(source_text):
    return [i for i, line in enumerate(source_text.splitlines(), 1) if STACK.search(line)]


SAMPLE_BODIES = [
    '{"run_id": "r1", "key": "channel", "value": "help-desk"}',
    '{"run_id": "r1", "key": "channel", "value": "bad\\ud800value"}',
    '{"run_id": "r1", "key": "bad\\udc00key", "value": "v"}',
    '{"run_id": "r1", "tags": [{"key": "customer", "value": "Geetha \\ud83d\\ude00"}]}',
]
SAMPLE_CLIENT = '''resp = requests.post(url, json=payload)
if resp.status_code != 200:
    log.error("scoring failed: %s", resp.json()["stack_trace"])
    detail = resp.json().get("stack_trace", "")
'''


def main(argv):
    for body in SAMPLE_BODIES:
        print(f'{body[:60]:<62} lone surrogates at: {find_surrogates(body) or "none"}')
    print('client lines reading stack_trace:', reads_stack_trace(SAMPLE_CLIENT))
    for path in argv:
        hits = reads_stack_trace(Path(path).read_text(encoding='utf-8', errors='replace'))
        if hits:
            print(f'{path}: stack_trace read at lines {hits}')


if __name__ == '__main__':
    main(sys.argv[1:])
