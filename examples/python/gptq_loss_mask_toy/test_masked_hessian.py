"""Tests for masked_hessian.py: directions that hold on seeds 1 to 7. Author: Sandeep Belgavi."""
import unittest

import numpy as np

import masked_hessian as mh


class MaskedHessianTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.runs = [mh.run(s) for s in range(1, 8)]

    def test_response_mask_lowers_response_error(self):
        for r in self.runs:
            self.assertLess(r['response_only']['response'], r['all_tokens']['response'])

    def test_dropping_bos_loses_its_compensation(self):
        for r in self.runs:
            self.assertGreater(r['response_only']['bos'], 2 * r['all_tokens']['bos'])
            self.assertLess(r['response_plus_bos']['bos'], 1.05 * r['all_tokens']['bos'])

    def test_prompt_tokens_pay_for_the_mask(self):
        for r in self.runs:
            self.assertGreater(r['response_plus_bos']['prompt'], 3 * r['all_tokens']['prompt'])

    def test_gptq_beats_round_to_nearest_on_calibrated_kinds(self):
        for r in self.runs:
            self.assertLess(r['all_tokens']['response'], r['round_to_nearest']['response'])

    def test_quantized_weights_are_on_the_grid(self):
        rng = np.random.default_rng(0)
        W = rng.normal(0, 0.2, (mh.D_OUT, mh.D_IN))
        X, _ = mh.tokens(rng, 2, mh.subspaces(rng))
        Q = mh.gptq(W, X)
        scale = np.max(np.abs(W), axis=1) / (2 ** (mh.BITS - 1) - 1)
        levels = Q / scale[:, None]
        self.assertTrue(np.allclose(levels, np.round(levels)))
        self.assertLessEqual(len(np.unique(np.round(levels))), 2 ** mh.BITS)


if __name__ == '__main__':
    unittest.main()
