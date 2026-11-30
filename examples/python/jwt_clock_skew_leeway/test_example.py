"""Author: Sandeep Belgavi. The model must agree with PyJWT for every recorded skew and leeway."""
import importlib.util
import json
import unittest
from pathlib import Path

import example

HERE = Path(__file__).parent
HAS_JWT = importlib.util.find_spec("jwt") is not None


class ClockSkew(unittest.TestCase):
    def test_model_matches_recorded_pyjwt_run(self):
        rows = [json.loads(l) for l in (HERE / "measured-pyjwt-2.15.1.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
        rows = [r for r in rows if "issuer_skew_s" in r]
        self.assertEqual(len(rows), 16)
        for r in rows:
            seen = r["with_nbf"]
            label = "accepted" if seen == "accepted" else "ExpiredSignatureError" if seen.startswith("Expired") else "ImmatureSignatureError (iat)"
            self.assertIn("(iat)" if label.endswith("(iat)") else "", seen)
            self.assertEqual(example.model(r["issuer_skew_s"], 0, 300, r["leeway_s"]), label, r)

    @unittest.skipUnless(HAS_JWT, "PyJWT not installed")
    def test_model_matches_live_pyjwt(self):
        for skew in (-400, -301, -30, 0, 2, 59, 61, 90):
            for leeway in (0, 60):
                self.assertEqual(example.pyjwt_decode(skew, 300, leeway), example.model(skew, 0, 300, leeway), (skew, leeway))

    def test_two_second_fast_issuer_fails_without_leeway(self):
        self.assertEqual(example.model(2, 0, 300, 0), "ImmatureSignatureError (iat)")
        self.assertEqual(example.model(2, 0, 300, 5), "accepted")

    def test_leeway_extends_every_token(self):
        start, end = example.acceptance_window(300, 60, 0)
        self.assertEqual((start, end), (0.0, 360))
        self.assertEqual(example.model(0, 359, 300, 60), "accepted")
        self.assertEqual(example.model(0, 360, 300, 60), "ExpiredSignatureError")

    def test_leeway_sizing(self):
        self.assertEqual(example.leeway_for([0.4, -1.8, 2.6, -0.2]), 7)


if __name__ == "__main__":
    unittest.main()
