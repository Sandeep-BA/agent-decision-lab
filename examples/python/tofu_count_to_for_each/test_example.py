"""Author: Sandeep Belgavi. The refactor gate and the recorded OpenTofu 1.13.11 plans."""
import json
import os
import unittest
from pathlib import Path

import example

HERE = Path(__file__).parent
EXPECTED = json.loads((HERE / "expected.json").read_text(encoding="utf-8"))


def change(address, actions, previous=None):
    c = {"address": address, "change": {"actions": actions}}
    if previous:
        c["previous_address"] = previous
    return c


class Gate(unittest.TestCase):
    def test_pure_moves_pass(self):
        plan = {"resource_changes": [change('terraform_data.shelf["alpha"]', ["no-op"], "terraform_data.shelf[0]")]}
        self.assertEqual(example.problems_in_plan(plan), [])

    def test_replacement_after_a_move_fails(self):
        plan = {"resource_changes": [change('terraform_data.shelf["beta"]', ["delete", "create"], "terraform_data.shelf[2]")]}
        self.assertEqual(example.problems_in_plan(plan), ['terraform_data.shelf["beta"]: delete+create'])

    def test_updates_and_reads_fail_too(self):
        plan = {"resource_changes": [change("a.b", ["update"]), change("data.x.y", ["read"])]}
        self.assertEqual(len(example.problems_in_plan(plan)), 2)

    def test_moved_blocks_follow_the_recorded_mapping(self):
        text = example.moved_blocks(["alpha", "beta"])
        self.assertIn('from = terraform_data.shelf[1]\n  to   = terraform_data.shelf["beta"]', text)


class RecordedPlans(unittest.TestCase):
    def steps(self):
        return {s["step"]: s for s in EXPECTED["steps"]}

    def test_recorded_version(self):
        self.assertEqual(EXPECTED["tofu"], "OpenTofu v1.13.11")

    def test_article_rows(self):
        s = self.steps()
        want = {"count: remove beta from the middle of the list": (1, 2, 0, 2),
                "for_each without moved blocks": (3, 3, 0, 6),
                "for_each with moved blocks, beta and gamma swapped": (2, 2, 3, 2),
                "for_each with moved blocks in the right order": (0, 0, 3, 0),
                "after that apply, remove beta": (0, 1, 0, 1)}
        for name, (create, delete, moved, problems) in want.items():
            self.assertEqual((s[name]["create"], s[name]["delete"], s[name]["moved"], len(s[name]["gate"])),
                             (create, delete, moved, problems), name)

    def test_removing_a_middle_item_replaces_a_different_shelf(self):
        self.assertIn("terraform_data.shelf[1]: delete+create", self.steps()["count: remove beta from the middle of the list"]["gate"])

    def test_swapped_mapping_is_caught_by_the_gate(self):
        gate = self.steps()["for_each with moved blocks, beta and gamma swapped"]["gate"]
        self.assertEqual(gate, ['terraform_data.shelf["beta"]: delete+create', 'terraform_data.shelf["gamma"]: delete+create'])


@unittest.skipUnless(os.environ.get("RUN_TOFU") == "1", "set RUN_TOFU=1 to run OpenTofu (downloads 1.13.11 unless TOFU is set)")
class LiveRun(unittest.TestCase):
    def test_live_run_matches_recording(self):
        self.assertEqual(example.run_steps(example.ensure_tofu()), EXPECTED)


if __name__ == "__main__":
    unittest.main()
