"""Print the deny and lookup table for each input against one OPA binary.

Author: Sandeep Belgavi.
Usage: python table.py --opa path/to/opa [--out recorded.json]
"""
import argparse
import json
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
ORDERS = ['key', 'decoy_key_decoy', 'decoy_key', 'key_decoy_key', 'key_key',
          'key_decoy_decoy', 'decoy_key_key']


def ev(opa, policy, inp, query):
    out = subprocess.run([opa, 'eval', '-i', inp, '-d', policy, '-f', 'raw', query],
                         capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def row(opa, name):
    inp = os.path.join(HERE, 'inputs', name + '.json')
    pol = os.path.join(HERE, 'policies', 'coll.rego')
    safe = os.path.join(HERE, 'policies', 'coll_safe.rego')
    return {
        'order': name.replace('_', ', '),
        'deny': ev(opa, pol, inp, 'data.poc.deny'),
        'count': ev(opa, pol, inp, 'count(data.poc.requested)'),
        'keys_by_lookup': ev(opa, pol, inp, '[k | data.poc.requested[k]]'),
        'safe_deny': ev(opa, safe, inp, 'data.poc.deny'),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--opa', default='opa')
    ap.add_argument('--out')
    a = ap.parse_args()
    ver = subprocess.run([a.opa, 'version'], capture_output=True, text=True,
                         check=True).stdout.splitlines()[0].split(':', 1)[1].strip()
    rows = [row(a.opa, n) for n in ORDERS]
    print(f'OPA {ver}')
    for r in rows:
        print(f"{r['order']:<20} deny={'yes' if r['deny'] else 'EMPTY':<6} count={r['count']} "
              f"lookups={len(r['keys_by_lookup'])} safe_deny={'yes' if r['safe_deny'] else 'EMPTY'}")
    if a.out:
        with open(a.out, 'w', encoding='utf-8', newline='\n') as f:
            json.dump({'opa_version': ver, 'rows': rows}, f, indent=2)
            f.write('\n')


if __name__ == '__main__':
    main()
