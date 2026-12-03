"""Author: Sandeep Belgavi. Fallback signature on small synthetic columns; needs pyarrow (see requirements.txt)."""
import json
import unittest
from pathlib import Path

HERE = Path(__file__).parent
RECORDED = json.loads((HERE / "recorded-pyarrow-26.0.1.json").read_text(encoding="utf-8"))


class Recorded(unittest.TestCase):
    def test_article_table(self):
        sizes = {d: {k: v["file_bytes"] for k, v in c.items()} for d, c in RECORDED["cases"].items()}
        self.assertEqual(sizes["1000"], {"default": 151298, "dictionary_off": 2468697, "limit_16MiB": 151298, "row_groups_100k": 198807})
        self.assertEqual(sizes["50000"], {"default": 6632362, "dictionary_off": 6537237, "limit_16MiB": 2330541, "row_groups_100k": 7479123})
        self.assertEqual(sizes["400000"], {"default": 7019241, "dictionary_off": 6927405, "limit_16MiB": 5088298, "row_groups_100k": 7866260})

    def test_encodings_list_cannot_reveal_fallback(self):
        healthy = RECORDED["cases"]["1000"]["default"]["encodings"]
        fallen_back = RECORDED["cases"]["50000"]["default"]["encodings"]
        self.assertEqual(healthy, fallen_back)
        self.assertIn("PLAIN", healthy)


try:
    import example
except ImportError:  # pyarrow not installed
    example = None


@unittest.skipIf(example is None, "pip install -r requirements.txt to run the live pyarrow checks")
class Live(unittest.TestCase):
    def test_low_cardinality_is_not_flagged(self):
        self.assertFalse(example.dictionary_report([f"ISBN-{(i * 7919) % 1000:013d}" for i in range(200_000)])["suspect_fallback"])

    def test_dictionary_over_the_limit_is_flagged(self):
        r = example.dictionary_report([f"ISBN-{(i * 7919) % 50_000:013d}" for i in range(200_000)])
        self.assertTrue(r["suspect_fallback"], r)

    def test_unique_column_is_not_flagged(self):
        # Every value distinct: a larger limit does not shrink it much, so the advice is to turn dictionaries off.
        r = example.dictionary_report([f"ISBN-{i:013d}" for i in range(200_000)])
        self.assertFalse(r["suspect_fallback"], r)


if __name__ == "__main__":
    unittest.main()
