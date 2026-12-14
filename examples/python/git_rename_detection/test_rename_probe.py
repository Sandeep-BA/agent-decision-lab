"""Tests for the Git rename probe. They build fresh temporary repositories. Author: Sandeep Belgavi."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

import rename_probe as rp


@unittest.skipUnless(shutil.which("git"), "git is not on PATH")
class RenameProbeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory(prefix="rename_probe_test_")
        cls.tmp = Path(cls._tmp.name)

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def test_default_threshold_is_fifty_percent(self):
        kept = rp.scenario_one_commit(self.tmp, 10)
        lost = rp.scenario_one_commit(self.tmp, 12)
        self.assertEqual(kept["status_default"], "R050 returns_policy.py policies/returns.py")
        self.assertTrue(kept["follow_default_reaches_origin"])
        self.assertTrue(lost["status_default"].startswith("A policies/returns.py"))
        self.assertFalse(lost["follow_default_reaches_origin"])
        self.assertTrue(lost["follow_M30_reaches_origin"])

    def test_rename_only_commit_keeps_history(self):
        r = rp.scenario_two_commits(self.tmp, 16)
        self.assertEqual(r["subjects"], ["rewrite returns policy", "rename only", "add returns policy"])

    def test_blame_needs_C_for_code_moved_between_files(self):
        r = rp.scenario_blame(self.tmp)
        self.assertEqual((r["blamed_on_original_commit_plain"], r["blamed_on_original_commit_C"]), (0, 12))

    def test_merge_follows_rename_only_below_threshold(self):
        small = rp.scenario_merge(self.tmp, 4)
        large = rp.scenario_merge(self.tmp, 12)
        self.assertTrue(small["fix_landed_in_new_path"])
        self.assertFalse(small["conflict"])
        self.assertTrue(large["conflict"])
        self.assertIn("modify/delete", large["conflict_message"])

    def test_rename_limit_skips_inexact_renames(self):
        renamed = rp.scenario_rename_limit(self.tmp, False)
        self.assertEqual((renamed["renames_found_default"], renamed["renames_found_l2"]), (4, 0))
        self.assertIn("rename detection was skipped", renamed["warning_l2"])

    def test_recorded_run_matches_a_fresh_run(self):
        recorded = json.loads(Path(__file__).with_name("recorded_run.json").read_text(encoding="utf-8"))
        fresh = rp.run()
        for key in ("one_commit", "two_commits", "blame", "merge", "rename_limit"):
            self.assertEqual(fresh[key], recorded[key], key)


if __name__ == "__main__":
    unittest.main()
