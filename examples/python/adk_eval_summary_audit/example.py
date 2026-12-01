"""Audit the synthetic help-desk eval result and pin the findings. Author: Sandeep Belgavi.
Usage: python example.py [path/to/x.evalset_result.json]   (exit code 1 when there are findings)
"""
import json
import sys

import audit

if __name__ == '__main__':
    path = sys.argv[1] if len(sys.argv) > 1 else 'fixtures/helpdesk.evalset_result.json'
    report = audit.audit(audit.load(path))
    for f in report['findings']:
        print(f"{f['eval_id']:16} {f['kind']:28} {f['detail']}")
    if len(sys.argv) == 1:
        with open('expected.json', 'w', encoding='utf-8', newline='\n') as f:
            json.dump(report, f, indent=1)
            f.write('\n')
    sys.exit(1 if report['findings'] else 0)
