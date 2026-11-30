"""Tests for the decision route check. Author: Sandeep Belgavi."""
import json, subprocess, sys, unittest
from pathlib import Path
import route

HERE = Path(__file__).resolve().parent


class RouteTests(unittest.TestCase):
    def test_example_output_matches_expected(self):
        out = subprocess.run([sys.executable, 'example.py'], cwd=HERE, capture_output=True, text=True, check=True).stdout
        self.assertEqual(json.loads(out), json.loads((HERE / 'expected.json').read_text(encoding='utf-8')))

    def test_end_state_passes_everything(self):
        self.assertEqual(route.audit(route.DECISIONS)['end_state_pass'], 6)

    def test_route_check_finds_the_three_wrong_routes(self):
        rows = {r['case']: r for r in route.audit(route.DECISIONS)['rows']}
        self.assertEqual([c for c, r in sorted(rows.items()) if not r['route_ok']], ['CASE-5103', 'CASE-5104', 'CASE-5106'])
        self.assertIn('version 2, expected 3', rows['CASE-5103']['problems'])
        self.assertIn('order belongs to CASE-5105', rows['CASE-5104']['problems'])

    def test_missing_provenance_fails_closed(self):
        self.assertEqual(route.route_check({'case': 'CASE-5106', 'amount': 2200}), ['missing order', 'missing version', 'missing rule'])

    def test_policy_version_follows_the_order_date(self):
        self.assertEqual(route.policy_on('2026-10-14')['version'], 2)
        self.assertEqual(route.policy_on('2026-10-15')['version'], 3)

    def test_a_correct_route_passes(self):
        self.assertEqual(route.route_check(dict(route.expected('CASE-5102'), case='CASE-5102')), [])


if __name__ == '__main__':
    unittest.main()
