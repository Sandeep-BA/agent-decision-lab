"""Expected outcomes for the pooling model. Author: Sandeep Belgavi."""
import json
import random
import unittest

import example
import model


class PoolingTest(unittest.TestCase):
    def test_matches_expected_json(self):
        with open('expected.json', encoding='utf-8') as f:
            self.assertEqual(example.build(), json.load(f))

    def test_unmasked_mean_depends_on_the_batch(self):
        m = model.run_preset('mean_unmasked_right')['metrics']
        self.assertEqual((m['pad_positions'], m['cosine_alone_vs_batch'], m['top_document_alone'], m['top_document_in_batch']),
                         (8, 0.768123, 'returns', 'tracking'))
        self.assertTrue(m['reads_pad_positions'])

    def test_mask_aware_pooling_is_batch_invariant_everywhere(self):
        rng = random.Random(1116)
        for _ in range(300):
            p = {'query': rng.choice(list(model.QUERIES)), 'pooling': rng.choice(['mean_masked', 'first_mask_aware', 'last_mask_aware']),
                 'padding_side': rng.choice(model.SIDES), 'partner_tokens': rng.randint(0, 40), 'pad_magnitude': rng.randint(0, 300),
                 'normalize': rng.choice(['yes', 'no'])}
            self.assertTrue(model.run(p)['metrics']['batch_invariant'], p)

    def test_fixed_position_pooling_breaks_on_the_padded_side_only(self):
        self.assertFalse(model.run_preset('last_fixed_right')['metrics']['batch_invariant'])
        self.assertTrue(model.run_preset('last_fixed_left')['metrics']['batch_invariant'])
        self.assertFalse(model.run_preset('first_fixed_left')['metrics']['batch_invariant'])
        self.assertTrue(model.run_preset('first_fixed_left', padding_side='right')['metrics']['batch_invariant'])

    def test_no_padding_no_change(self):
        m = model.run_preset('mean_unmasked_right', partner_tokens=0)['metrics']
        self.assertEqual((m['pad_positions'], m['batch_invariant']), (0, True))

    def test_zero_pads_change_length_not_direction(self):
        self.assertTrue(model.run_preset('mean_unmasked_zero_pads')['metrics']['batch_invariant'])
        m = model.run_preset('mean_unmasked_zero_pads', normalize='no')['metrics']
        self.assertEqual(m['cosine_alone_vs_batch'], 1.0)
        self.assertFalse(m['batch_invariant'])

    def test_invalid_inputs(self):
        for over in ({'pooling': 'max'}, {'padding_side': 'both'}, {'partner_tokens': 41}, {'pad_magnitude': -1},
                     {'partner_tokens': 2.5}, {'normalize': True}, {'query': 'unknown'}):
            with self.assertRaises(ValueError, msg=str(over)):
                model.run_preset('mean_masked_right', **over)


if __name__ == '__main__':
    unittest.main()
