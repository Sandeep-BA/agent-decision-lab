"""Tests for policy.py. Author: Sandeep Belgavi. Run: python -m unittest -v"""
import unittest

from policy import Pull, classify, layer_url, scenarios


def verdicts(log):
    return [e['verdict'] for e in log]


class DestinationPolicy(unittest.TestCase):
    def test_classes(self):
        cases = {'10.1.2.3': 'private', '172.31.0.1': 'private', '172.32.0.1': 'public', '192.168.9.9': 'private',
                 '127.0.0.1': 'loopback', '169.254.169.254': 'metadata', '169.254.10.10': 'link-local',
                 '100.64.0.1': 'carrier-nat', '100.128.0.1': 'public', '198.18.0.10': 'testing',
                 '224.0.0.1': 'reserved', '192.0.0.9': 'public', '34.120.10.5': 'public'}
        for ip, cls in cases.items():
            self.assertEqual(classify(ip), cls, ip)

    def test_documented_topologies(self):
        s = scenarios()
        self.assertEqual(verdicts(s['public registry, private blob store']), ['allowed', 'allowed', 'denied'])
        self.assertEqual(verdicts(s['public registry, realm on the metadata address']), ['allowed', 'denied'])
        self.assertIn('scheme not permitted', s['public registry, realm on the metadata address'][1]['why'])
        self.assertIn('class metadata', s['public registry, realm on the metadata address'][1]['why'])
        self.assertEqual(verdicts(s['private registry, other private and carrier NAT']), ['allowed', 'allowed', 'denied'])
        self.assertEqual(verdicts(s['https registry, http realm']), ['allowed', 'denied'])
        self.assertEqual(verdicts(s['local registry 127.0.0.1:5000']), ['allowed', 'allowed'])
        self.assertEqual(verdicts(s['registry through HTTPS_PROXY, NO_PROXY private blobs']), ['allowed', 'denied'])
        self.assertEqual(verdicts(s['first request fails before a response']), ['allowed', 'denied', 'allowed', 'allowed'])
        self.assertEqual(verdicts(s['report-only mode']), ['allowed', 'allowed (report-only)'])

    def test_localhost_on_443_needs_https(self):
        p = Pull('https', 'localhost', 443, '127.0.0.1')
        self.assertEqual(p.request('manifest', 'http', 'localhost', '127.0.0.1'), 'denied')
        self.assertEqual(p.request('manifest', 'https', 'localhost', '127.0.0.1'), 'allowed')

    def test_proxied_requests_get_a_scheme_check_only(self):
        p = Pull('https', 'registry.belgavi.example', 443, '34.120.10.5')
        self.assertEqual(p.request('blob', 'https', 'blobs.internal.example', '10.0.0.9', proxied=True), 'allowed')
        self.assertEqual(p.request('realm', 'http', 'auth.belgavi.example', '34.120.10.9', proxied=True), 'denied')
        self.assertIsNone(p.recorded)

    def test_layer_urls(self):
        self.assertEqual(layer_url('https', '151.101.1.1'), 'fetched')
        self.assertTrue(layer_url('http', '151.101.1.1').startswith('denied'))
        self.assertTrue(layer_url('https', '10.1.2.3').startswith('denied'))


if __name__ == '__main__':
    unittest.main()
