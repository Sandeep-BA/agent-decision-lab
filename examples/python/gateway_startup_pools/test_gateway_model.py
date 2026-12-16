"""Tests: the two tables printed in the guide, plus invariants. Author: Sandeep Belgavi."""
import itertools
import json
import unittest
from pathlib import Path

from gateway_model import POLICIES, STATES, boot, route, tables


class GatewayModelTest(unittest.TestCase):
    def test_matches_expected_output(self):
        expected = json.loads((Path(__file__).parent / 'expected_output.json').read_text(encoding='utf-8'))
        self.assertEqual(tables(), expected)

    def test_old_policy_is_ready_but_fails_virtual_keys(self):
        r = tables()['tls_mismatch_on_native_pool'][0]
        self.assertEqual((r['starts'], r['readiness'], r['master']['status'], r['virtual']['status']), (True, 'ready', 200, 503))

    def test_new_policies_refuse_tls_mismatch(self):
        for r in tables()['tls_mismatch_on_native_pool'][1:]:
            self.assertFalse(r['starts'])

    def test_blackhole_waits(self):
        rows = tables()['blackholed_native_pool']
        self.assertEqual([r['boot_wait_s'] for r in rows], [60, 5, 60])
        self.assertEqual(rows[0]['first_virtual_key_request']['wait_s'], 60)
        self.assertFalse(rows[1]['starts'])

    def test_never_ready_with_a_failed_pool_under_check_all(self):
        for orm, native in itertools.product(STATES, STATES):
            gw = boot('check_all', {'orm': orm, 'native': native}, 5, 60)
            self.assertEqual(gw['starts'], orm == native == 'ok')

    def test_degraded_start_serves_master_keys(self):
        gw = boot('check_all_allow_degraded', {'orm': 'ok', 'native': 'refused'}, 5, 60)
        self.assertTrue(gw['starts'])
        self.assertEqual(route(gw, 'master')['status'], 200)
        self.assertEqual(route(gw, 'virtual')['status'], 503)

    def test_rejects_unknown_input(self):
        with self.assertRaises(ValueError):
            boot('check_some', {'orm': 'ok', 'native': 'ok'}, 5, 60)
        self.assertIn('check_all', POLICIES)


if __name__ == '__main__':
    unittest.main()
