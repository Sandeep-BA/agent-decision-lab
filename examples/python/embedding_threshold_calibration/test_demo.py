"""Thresholds measured on one model fail on another. Author: Sandeep Belgavi."""
import unittest
from demo import RESULT


class ThresholdTests(unittest.TestCase):
    def test_transfer_failures(self):
        a = RESULT["minilm_threshold_on_nomic"]
        self.assertEqual((a["matches"], a["false_matches"], a["precision"]), (24, 12, 0.5))
        b = RESULT["nomic_threshold_on_minilm"]
        self.assertEqual((b["matches"], b["missed"], b["recall"]), (2, 10, 0.17))

    def test_calibration(self):
        self.assertEqual(RESULT["nomic_calibrated"], 0.8931)
        self.assertEqual(RESULT["minilm_calibrated"], 0.6345)
        self.assertEqual(RESULT["nomic_cost3"], {0.8516: 9.0, 0.8931: 3.0})


if __name__ == "__main__":
    unittest.main()
