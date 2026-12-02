"""Apply the attack corpus to each handler and summarise. Author: Sandeep Belgavi.

Run: python example.py            (prints JSON; compare with expected.json)
"""
import json
from pathlib import Path

import binding

CORPUS = json.loads((Path(__file__).resolve().parent / 'fixtures' / 'corpus.json').read_text(encoding='utf-8'))


def main():
    out = {}
    for handler in binding.HANDLERS:
        cases = {c['id']: binding.attack(handler, c['body']) for c in CORPUS}
        out[handler] = {
            'requests_that_changed_a_protected_field': sorted(k for k, v in cases.items() if v['protected_fields_changed']),
            'requests_that_stored_an_unknown_key': sorted(k for k, v in cases.items() if v['unknown_keys_stored']),
            'requests_rejected': sorted(k for k, v in cases.items() if v['rejected']),
            'cases': cases,
        }
    return out


if __name__ == '__main__':
    print(json.dumps(main(), indent=2))
