"""Author: Sandeep Belgavi. Arithmetic checks for the size-budget worked example."""
import json
import unittest
from pathlib import Path

import budget

HERE = Path(__file__).parent
FX = json.loads((HERE / "fixtures.json").read_text(encoding="utf-8"))


class Budget(unittest.TestCase):
    def test_worked_example_matches_expected(self):
        self.assertEqual(budget.worked_example(FX), json.loads((HERE / "expected.json").read_text(encoding="utf-8")))

    def test_bits_per_weight_from_block_layout(self):
        self.assertEqual([budget.bpw(t) for t in ("Q4_K", "Q5_K", "Q6_K", "Q8_0", "Q2_K")], [4.5, 5.5, 6.5625, 8.5, 2.625])

    def test_parameter_count_of_the_shape(self):
        self.assertEqual(budget.params(FX["config"])["total"], 7615283200)

    def test_kv_cache_scales_linearly_with_context(self):
        a = budget.kv_cache_bytes(FX["config"], 16384)
        self.assertEqual(budget.kv_cache_bytes(FX["config"], 32768), 2 * a)
        self.assertEqual(a, 939524096)

    def test_two_type_mix_hits_the_target(self):
        s = budget.two_type_mix(5.9219, "Q5_K", "Q6_K")
        self.assertAlmostEqual(s * 6.5625 + (1 - s) * 5.5, 5.9219, places=4)
        with self.assertRaises(ValueError):
            budget.two_type_mix(7.0, "Q5_K", "Q6_K")

    def test_recorded_real_file_mix_is_self_consistent(self):
        m = json.loads((HERE / "measured-qwen2.5-1.5b-ollama.json").read_text(encoding="utf-8"))
        self.assertEqual(sum(r["bytes"] for r in m["types"].values()), m["tensor_bytes"])
        self.assertAlmostEqual(m["tensor_bytes"] * 8 / m["elements"], m["average_bpw"], places=3)
        self.assertGreater(m["average_bpw"], budget.bpw("Q4_K"))  # a Q4_K_M file is not 4.5 bpw


if __name__ == "__main__":
    unittest.main()
