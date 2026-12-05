"""Article numbers and recorded probe evidence. Author: Sandeep Belgavi."""
import json, unittest
from pathlib import Path
from demo import report


class CoverageTests(unittest.TestCase):
    def test_article_default(self):
        r = report(chunk=400, overlap=50, limit=256, prefix=8, special=2)
        self.assertEqual((r["usable"], len(r["chunks"]), r["uncovered_tokens"], r["uncovered_percent"]), (246, 4, 416, 29.7))
        self.assertEqual(r["unreachable"], ["F2", "F5"])

    def test_sized_chunks_cover_everything(self):
        r = report(chunk=240, overlap=40, limit=256, prefix=8, special=2)
        self.assertEqual((len(r["chunks"]), r["uncovered_tokens"]), (7, 0))

    def test_reject_mode_indexes_nothing(self):
        r = report(chunk=400, overlap=50, limit=256, prefix=8, special=2, mode="reject")
        self.assertEqual(r["uncovered_tokens"], 1400)


class RecordedProbeTests(unittest.TestCase):
    def test_caps_and_identical_vectors(self):
        rows = json.loads(Path(__file__).with_name("recorded-output.json").read_text())["rows"]
        for row in rows:
            cap = 256 if row["model"] == "all-minilm" else 2048
            capped = row["tokens_counted_single_input"] == cap
            self.assertEqual(capped, row["cosine_different_tails"] == 1.0, row)
            self.assertEqual(capped, row["truncate_false_error"], row)
            self.assertLessEqual(row["tokens_counted_single_input"], cap)


if __name__ == "__main__":
    unittest.main()
