"""Author: Sandeep Belgavi. Offline checks of the recorded run and of the end-marker check."""
import json
import unittest
from pathlib import Path

import example

REC = json.loads((Path(__file__).parent / "recorded" / "ollama-0.40.18.json").read_text(encoding="utf-8"))["runs"]


class StopSequenceCut(unittest.TestCase):
    def test_stop_sequence_cut_reports_the_same_reason_as_a_complete_answer(self):
        for model, runs in REC.items():
            self.assertEqual(runs["no_stop"]["done_reason"], "stop", model)
            self.assertTrue(runs["no_stop"]["has_code_fence"], model)
            for cut in ("stop_fence", "stop_blank_line"):
                self.assertEqual(runs[cut]["done_reason"], "stop", (model, cut))
                self.assertFalse(runs[cut]["has_code_fence"], (model, cut))
                self.assertLess(runs[cut]["chars"], runs["no_stop"]["chars"], (model, cut))
            self.assertEqual(runs["num_predict_20"]["done_reason"], "length", model)
            self.assertEqual(runs["compat_stop_fence"]["finish_reason"], runs["compat_no_stop"]["finish_reason"])
            self.assertEqual(runs["compat_max_tokens_20"]["finish_reason"], "length")

    def test_recorded_sizes(self):
        self.assertEqual([REC["qwen2.5:0.5b-instruct"][k]["chars"] for k in ("no_stop", "stop_fence", "stop_blank_line")], [1481, 559, 69])
        self.assertEqual([REC["qwen2.5:1.5b"][k]["eval_count"] for k in ("no_stop", "stop_fence", "stop_blank_line")], [505, 221, 16])

    def test_end_marker_turns_a_silent_cut_into_an_error(self):
        complete = "Two paragraphs.\n\n" + example.FENCE + "python\nprint(1)\n" + example.FENCE + "\n" + example.SENTINEL + "\n"
        self.assertTrue(example.finish(complete, "stop").endswith(example.FENCE))
        with self.assertRaises(ValueError):
            example.finish("Two paragraphs, then the example:\n\n", "stop")
        with self.assertRaises(ValueError):
            example.finish(complete, "length")

    def test_fence_check(self):
        self.assertTrue(example.fences_balanced("a\n" + example.FENCE + "\nx\n" + example.FENCE))
        self.assertFalse(example.fences_balanced("intro only"))


if __name__ == "__main__":
    unittest.main()
