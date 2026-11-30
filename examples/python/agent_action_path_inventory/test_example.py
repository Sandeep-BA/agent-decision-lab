"""Tests for the action path inventory. Author: Sandeep Belgavi."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

import inventory

HERE = Path(__file__).resolve().parent


class InventoryTests(unittest.TestCase):
    def test_fifteen_paths(self):
        self.assertEqual(len(inventory.PATHS), 15)

    def test_only_tool_channels_are_checked(self):
        r = inventory.run(False)
        self.assertEqual(r['counts'], {'checked': 3, 'prevented': 0, 'bypassed': 5})
        checked = {row['path'].split()[0] for row in r['rows'] if row['outcome'] == 'checked'}
        self.assertEqual(checked, {'P3', 'P6', 'P7'})

    def test_unverified_egress_filter_does_not_count(self):
        r = inventory.run(True)
        self.assertEqual(r['unverified_controls'], ['egress_filter'])
        self.assertEqual(r['counts']['prevented'], 1)

    def test_a_control_without_deny_records_is_not_ready(self):
        self.assertFalse(inventory.ready('egress_filter'))
        self.assertFalse(inventory.ready('kernel_monitor'))

    def test_example_prints_expected(self):
        out = subprocess.run([sys.executable, 'example.py'], cwd=HERE, capture_output=True, text=True, check=True).stdout
        self.assertEqual(json.loads(out), json.loads((HERE / 'expected.json').read_text(encoding='utf-8')))


if __name__ == '__main__':
    unittest.main()
