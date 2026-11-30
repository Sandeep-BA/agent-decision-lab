"""Tests for the restartable chunked batch. Author: Sandeep Belgavi."""
import json
import sqlite3
import subprocess
import sys
import unittest
from pathlib import Path
import batch as B


class BatchTest(unittest.TestCase):
    def test_restart_redoes_only_the_uncommitted_part_of_a_chunk(self):
        for chunk, redo in ((10, 3), (50, 13), (200, 63)):
            r = B.run_to_completion(500, chunk, crash_points=(263,))
            self.assertEqual((r['attempts'], r['redone_model_calls']), (2, redo), chunk)

    def test_item_keys_stop_the_external_system_from_tagging_twice(self):
        keyed = B.run_to_completion(500, 50, crash_points=(263,), keyed=True)
        unkeyed = B.run_to_completion(500, 50, crash_points=(263,), keyed=False)
        self.assertEqual((keyed['cases_tagged_twice'], keyed['duplicates_prevented_by_key']), (0, 13))
        self.assertEqual(unkeyed['cases_tagged_twice'], 13)

    def test_two_crashes_still_finish_with_every_case_tagged_once(self):
        r = B.run_to_completion(500, 50, crash_points=(263, 120))
        self.assertEqual((r['attempts'], r['tags_applied'], r['cases_tagged_twice']), (3, 495, 0))

    def test_poison_items_are_skipped_and_logged_up_to_the_limit(self):
        self.assertEqual(B.run_to_completion(500, 50)['skipped'], 5)
        with self.assertRaisesRegex(B.SkipLimitExceeded, '4 skipped items exceed the skip limit of 3'):
            B.run_to_completion(500, 50, skip_limit=3)

    def test_checkpoint_and_skip_log_roll_back_together(self):
        db, desk = sqlite3.connect(':memory:'), B.HelpDesk()
        with self.assertRaises(B.Crash):
            B.run(db, desk, 'r', B.cases(120), chunk=50, crash_after=110)
        self.assertEqual(db.execute('select next_index from checkpoint').fetchone()[0], 100)
        self.assertEqual(db.execute('select count(*) from skips').fetchone()[0], 1)

    def test_expected_output(self):
        out = subprocess.run([sys.executable, 'example.py'], capture_output=True, text=True, cwd=Path(__file__).parent, check=True).stdout
        self.assertEqual(json.loads(out), json.loads(Path(__file__).with_name('expected.json').read_text(encoding='utf-8')))


if __name__ == '__main__':
    unittest.main()
