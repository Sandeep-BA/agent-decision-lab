"""Tests for resolver.py, including agreement with measured framework behaviour. Author: Sandeep Belgavi.
Run: python -m unittest -v"""
import json
import unittest
from pathlib import Path

from resolver import ADDR, arrive, resolve, role, run

HERE = Path(__file__).resolve().parent
PY = json.loads((HERE / 'measured_python.json').read_text())
EXPRESS = json.loads((HERE / 'measured_express.json').read_text())
SCENARIO_PATHS = {'honest, two proxies': ('cdn_lb', 'none'), 'spoofed first entry, two proxies': ('cdn_lb', 'one'),
                  'direct to app, spoofed header': ('direct', 'one'), 'one proxy only (CDN bypassed to LB)': ('lb', 'one')}


def model(name, strategy, hops=0, trusted='lb'):
    path, spoof = SCENARIO_PATHS[name]
    header, peer, _ = arrive(path, spoof, 'append')
    return resolve(header, peer, strategy, hops, trusted)


class AgreesWithFrameworks(unittest.TestCase):
    def test_versions(self):
        self.assertEqual(PY['versions'], {'werkzeug': '3.1.9', 'uvicorn': '0.58.0'})
        self.assertEqual(EXPRESS['express'], '5.3.0')

    def test_headers_match_the_model(self):
        for row in PY['rows']:
            header, peer, _ = arrive(*SCENARIO_PATHS[row['scenario']], 'append')
            self.assertEqual((', '.join(header), peer), (row['header'], row['peer']), row['scenario'])

    def test_werkzeug_proxyfix_is_count_strict(self):
        for row in PY['rows']:
            for n in (1, 2, 3):
                self.assertEqual(model(row['scenario'], 'count_strict', n), row[f'werkzeug x_for={n}'], (row['scenario'], n))

    def test_uvicorn_trusted_hosts_is_trusted_list(self):
        for row in PY['rows']:
            self.assertEqual(model(row['scenario'], 'trusted_list', trusted='lb'), row['uvicorn trusted=LB only'], row['scenario'])
            self.assertEqual(model(row['scenario'], 'trusted_list', trusted='lb_cdn'), row['uvicorn trusted=LB and CDN'], row['scenario'])
            self.assertEqual(model(row['scenario'], 'trust_all'), row['uvicorn trusted=*'], row['scenario'])

    def test_express_trust_proxy(self):
        for row in EXPRESS['rows']:
            s = row['scenario']
            self.assertEqual(model(s, 'peer'), row['trust proxy=false'], s)
            for n in (1, 2):
                self.assertEqual(model(s, 'count_clamp', n), row[f'trust proxy={n}'], (s, n))
            self.assertEqual(model(s, 'trust_all'), row['trust proxy=true'], s)
            self.assertEqual(model(s, 'trusted_list', trusted='lb_cdn'), row['trust proxy=loopback,10.0.0.5,198.51.100.7'], s)

    def test_strict_and_clamped_differ_when_the_header_is_short(self):
        self.assertEqual(model('direct to app, spoofed header', 'count_strict', 2), ADDR['client'])
        self.assertEqual(model('direct to app, spoofed header', 'count_clamp', 2), ADDR['fake1'])


class Model(unittest.TestCase):
    def test_outcomes(self):
        self.assertEqual(run()['outcome'], 'true_client')
        self.assertEqual(run(strategy='trust_all')['outcome'], 'spoofed_address_accepted')
        self.assertEqual(run(path='lb')['outcome'], 'spoofed_address_accepted')
        self.assertEqual(run(path='lb', strategy='trusted_list')['outcome'], 'true_client')
        self.assertEqual(run(lbMode='overwrite')['outcome'], 'proxy_address_reported')
        self.assertEqual(run(hops=1)['outcome'], 'proxy_address_reported')

    def test_roles(self):
        self.assertEqual([role(ADDR[k]) for k in ('client', 'fake2', 'cdn')], ['true client', 'spoofed', 'proxy address (CDN)'])

    def test_vectors_shared_with_the_lab(self):
        vectors = json.loads((HERE / 'vectors.json').read_text())
        self.assertEqual(len(vectors), 900)
        for inputs, ip in vectors:
            self.assertEqual(run(**inputs)['ip'], ip, inputs)

    def test_invalid_input(self):
        for bad in ({'path': 'vpn'}, {'hops': 5}, {'hops': True}, {'trusted': 'private'}, {'strategy': 'rightmost'}):
            with self.assertRaises(ValueError):
                run(**bad)


if __name__ == '__main__':
    unittest.main()
