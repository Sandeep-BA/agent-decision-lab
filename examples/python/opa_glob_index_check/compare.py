"""Find inputs where OPA's rule index and full evaluation disagree.

Author: Sandeep Belgavi. Runs every policy twice per input, once normally and
once with --disable-indexing, and reports inputs whose decisions differ.

Usage: python compare.py --opa path/to/opa [--out results.json]
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))

# (policy file, input field, base values, delimiters used by that policy)
CASES = [
    ('glob.rego', 'filename', ['setup.exe', 'report.pdf', 'a.b.exe'], ['.']),
    ('glob_multi.rego', 'path', ['bin.tool.sh', 'etc:x:conf'], ['.', ':']),
    ('glob_safe.rego', 'filename', ['setup.exe'], ['.']),
]


def hostile_variants(value, delimiters):
    """The value itself, then one copy per delimiter position with a backslash in front."""
    out = [value]
    for i, ch in enumerate(value):
        if ch in delimiters:
            out.append(value[:i] + '\\' + value[i:])
    return out


def run(opa, policy, doc, query='data.poc.deny', *flags):
    with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False, encoding='utf-8') as f:
        json.dump(doc, f)
        path = f.name
    try:
        cmd = [opa, 'eval', '-i', path, '-d', policy, '-f', 'raw', *flags, query]
        res = subprocess.run(cmd, capture_output=True, text=True, check=True)
        return sorted(json.loads(res.stdout))
    finally:
        os.unlink(path)


def disagreements(opa, policy, inputs, query='data.poc.deny'):
    found = []
    for name, doc in inputs.items():
        fast = run(opa, policy, doc, query)
        slow = run(opa, policy, doc, query, '--disable-indexing')
        if fast != slow:
            found.append((name, fast, slow))
    return found


def check(opa):
    report = {}
    for policy, field, values, delims in CASES:
        inputs = {}
        for v in values:
            for h in hostile_variants(v, delims):
                inputs[h] = {field: h}
        path = os.path.join(HERE, 'policies', policy)
        report[policy] = {
            'inputs': len(inputs),
            'disagreements': [
                {'value': n, 'indexed': fast, 'unindexed': slow}
                for n, fast, slow in disagreements(opa, path, inputs)
            ],
        }
    return report


def version(opa):
    out = subprocess.run([opa, 'version'], capture_output=True, text=True, check=True).stdout
    return out.splitlines()[0].split(':', 1)[1].strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--opa', default='opa')
    ap.add_argument('--out')
    a = ap.parse_args()
    result = {'opa_version': version(a.opa), 'policies': check(a.opa)}
    text = json.dumps(result, indent=2)
    print(text)
    if a.out:
        with open(a.out, 'w', encoding='utf-8', newline='\n') as f:
            f.write(text + '\n')
    total = sum(len(p['disagreements']) for p in result['policies'].values())
    print(f'disagreements: {total}', file=sys.stderr)
    return 1 if total else 0


if __name__ == '__main__':
    sys.exit(main())
