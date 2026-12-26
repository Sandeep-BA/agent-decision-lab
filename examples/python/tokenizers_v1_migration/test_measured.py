"""Check the two recorded probe runs. Author: Sandeep Belgavi."""
import json
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
A, B = (json.loads((HERE / f"measured_{v}.json").read_text(encoding="utf-8")) for v in ("0.23.3", "1.0.1"))


class MeasuredTest(unittest.TestCase):
    def test_same_corpus(self):
        self.assertEqual((A["version"], B["version"]), ("0.23.3", "1.0.1"))
        self.assertEqual((A["documents"], A["characters"]), (B["documents"], B["characters"]))

    def test_ids_are_identical_for_five_tokenizers(self):
        self.assertEqual(len(A["tokenizers"]), 5)
        for name, x in A["tokenizers"].items():
            y = B["tokenizers"][name]
            self.assertEqual(x["ids_sha256"], y["ids_sha256"], name)
            self.assertEqual(x["short_ids"], y["short_ids"], name)

    def test_api_that_moved(self):
        for call in ("tokenizer.encode(text)", "encoding.offsets", "encoding.word_ids", "decode_batch", "import tokenizers.trainers"):
            self.assertTrue(A["api"][call].startswith("ok"), call)
            self.assertFalse(B["api"][call].startswith("ok"), call)

    def test_saved_format_changed(self):
        self.assertEqual((A["saved_format"], B["saved_format"]), ("1.0", "2.0"))


if __name__ == "__main__":
    unittest.main()
