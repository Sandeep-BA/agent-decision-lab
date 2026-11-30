"""Tests for the SQLite foreign key probes. Author: Sandeep Belgavi."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

import fk

HERE = Path(__file__).resolve().parent


class ForeignKeyTests(unittest.TestCase):
    def test_default_connection_does_not_enforce(self):
        r = fk.default_is_off()
        self.assertEqual(r['pragma_foreign_keys'], 0)
        self.assertEqual(r['orphan_insert'], 'ok')
        self.assertEqual(r['lines_left_after_parent_delete'], 1, 'ON DELETE CASCADE does nothing while off')

    def test_enabled_connection_enforces_and_cascades(self):
        r = fk.enabled()
        self.assertTrue(r['orphan_insert'].startswith('IntegrityError'))
        self.assertEqual(r['lines_left_after_parent_delete'], 0)

    def test_pragma_inside_a_transaction_is_a_no_op(self):
        r = fk.pragma_inside_transaction()
        self.assertEqual(r['state_after_pragma_in_transaction'], 0)
        self.assertEqual(r['state_after_commit'], 0)

    def test_python_autocommit_false_ignores_the_pragma(self):
        r = fk.python_autocommit_false()
        self.assertEqual((r['autocommit_false_state'], r['in_transaction'], r['autocommit_true_state']), (0, True, 1))

    def test_setting_is_per_connection(self):
        r = fk.per_connection()
        self.assertEqual((r['connection_a'], r['connection_b'], r['orphan_insert_via_b']), (1, 0, 'ok'))

    def test_existing_orphans_survive_and_are_reported(self):
        r = fk.check_existing_orphans()
        self.assertEqual(r['rows_after_enabling'], 4)
        self.assertEqual([row[1] for row in r['foreign_key_check']], [2, 3, 4])
        self.assertEqual(r['update_non_key_column_of_orphan'], 'ok')
        self.assertTrue(r['update_key_to_missing_parent'].startswith('IntegrityError'))

    def test_deferred_constraint_checked_at_commit(self):
        r = fk.deferred()
        self.assertEqual(r['child_before_parent_in_transaction'], 'ok')
        self.assertEqual(r['commit_with_parent_added'], 'ok')
        self.assertTrue(r['commit_with_missing_parent'].startswith('IntegrityError'))
        self.assertTrue(r['transaction_still_open_after_failed_commit'])

    def test_example_prints_expected(self):
        out = subprocess.run([sys.executable, 'example.py'], cwd=HERE, capture_output=True, text=True, check=True).stdout
        self.assertEqual(json.loads(out), json.loads((HERE / 'expected.json').read_text(encoding='utf-8')))


if __name__ == '__main__':
    unittest.main()
