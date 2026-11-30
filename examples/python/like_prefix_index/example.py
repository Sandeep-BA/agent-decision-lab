"""Summarise recorded_pg18.json into the index choice table used in the guide. Author: Sandeep Belgavi.
Offline: reads the recording made by probe.py; standard library only.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
NEEDS = ('like_prefix', 'order_by_limit', 'range_ge_lt')


def uses_index(node):
    return node.startswith(('Index', 'Bitmap'))


def summarise(rec):
    table = {}
    for setup, res in rec['results'].items():
        table[setup] = {q: uses_index(v['seqscan_off']) for q, v in res.items()}
    covers_all = [s for s, row in table.items() if all(row[q] for q in NEEDS)]
    return {'server_version': rec['server_version'], 'collation': rec['database_collation']['locale'],
            'index_usable': table, 'setups_covering_like_order_and_range': covers_all}


if __name__ == '__main__':
    print(json.dumps(summarise(json.loads((HERE / 'recorded_pg18.json').read_text(encoding='utf-8'))), indent=2))
