"""Tests read the three recorded runs; FastAPI is not needed. Author: Sandeep Belgavi."""
import json
import unittest
from pathlib import Path

A, B, C = (json.loads((Path(__file__).parent / f"measured_{v}.json").read_text(encoding="utf-8")) for v in ("0.168.5", "0.169.0", "0.169.1"))


class StringParameterTest(unittest.TestCase):
    def test_only_the_patch_release_changed_the_results(self):
        self.assertEqual({k: v for k, v in A.items() if k != "fastapi"}, {k: v for k, v in B.items() if k != "fastapi"})

    def test_unions_with_str_convert_now(self):
        self.assertEqual((B["query"]["int | str"]["0042"], C["query"]["int | str"]["0042"]), ("str '0042'", "int 42"))
        self.assertEqual((B["query"]["bool | str"]["no"], C["query"]["bool | str"]["no"]), ("str 'no'", "bool False"))
        self.assertEqual(C["query"]["str | int"]["42"], "str '42'")

    def test_strict_types_accept_text_now(self):
        self.assertEqual((B["query"]["int strict"]["5"], C["query"]["int strict"]["5"]), ("422 int_type", "int 5"))

    def test_lists_models_and_json_bodies_did_not_change(self):
        self.assertEqual(C["containers"], {"list and single": [["1", "2"], 3], "model field": "3"})
        self.assertEqual(C["places for int | str = 42"]["json body"], "str '42'")

    def test_ordinary_types_did_not_change(self):
        for t in ("int", "bool", "date", "int | None", "bool | int", "Literal[1, 2]", "str"):
            self.assertEqual(B["query"][t], C["query"][t], t)


if __name__ == "__main__":
    unittest.main()
