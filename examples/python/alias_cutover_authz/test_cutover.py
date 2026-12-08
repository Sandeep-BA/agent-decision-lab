"""Tests for the alias repoint rule and the guarded cutover. Author: Sandeep Belgavi."""
import json
import unittest
from pathlib import Path

from cutover import can_repoint, contains_fix
from demo import replay

HERE = Path(__file__).parent


class AliasCutover(unittest.TestCase):
    def test_expected_output_matches(self):
        expected = json.loads((HERE / "expected_output.json").read_text(encoding="utf-8"))
        self.assertEqual(replay(), expected)

    def test_scratch_role_before_and_after_fix(self):
        pre = {"update_aliases": ["Scratch_*"], "server": "1.39.4"}
        post = {"update_aliases": ["Scratch_*"], "server": "1.41.1"}
        self.assertEqual(can_repoint(pre, "Books", "Books_v3", "Scratch_tmp"), (True, "ok"))
        self.assertEqual(can_repoint(post, "Books", "Books_v3", "Scratch_tmp"),
                         (False, "403: no update_aliases on Scratch_tmp"))

    def test_denial_does_not_name_current_target(self):
        post = {"update_aliases": ["Scratch_*"], "server": "1.41.1"}
        _, why = can_repoint(post, "Books", "Books_v3", "Scratch_tmp")
        self.assertNotIn("Books_v3", why)

    def test_wildcard_role_defeats_the_check(self):
        broad = {"update_aliases": ["*"], "server": "1.41.1"}
        self.assertTrue(can_repoint(broad, "Books", "Books_v3", "Scratch_tmp")[0])

    def test_cutover_refuses_partial_collection_then_moves(self):
        rows = {r["to"]: r for r in replay() if r["role"] == "catalog-release"}
        self.assertFalse(rows["Books_v5_partial"]["cutover"]["moved"])
        self.assertEqual(rows["Books_v5_partial"]["alias_now"], "Books_v3")
        self.assertTrue(rows["Books_v4"]["cutover"]["moved"])
        self.assertEqual(rows["Books_v4"]["cutover"]["rollback_to"], "Books_v3")
        self.assertEqual(rows["Books_v4"]["audit"][-1]["result"], "moved")

    def test_release_lines(self):
        self.assertTrue(contains_fix("1.41.1"))
        self.assertTrue(contains_fix("1.40.9"))
        self.assertFalse(contains_fix("1.40.8"))
        self.assertFalse(contains_fix("1.41.0"))
        self.assertFalse(contains_fix("1.39.12"))


if __name__ == "__main__":
    unittest.main()
