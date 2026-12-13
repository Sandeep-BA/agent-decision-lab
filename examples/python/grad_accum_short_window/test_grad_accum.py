"""Tests for the accumulation-window probe and model. Author: Sandeep Belgavi."""
import importlib.metadata as md
import importlib.util
import json
import unittest
from pathlib import Path

from window_model import step_values

HERE = Path(__file__).parent
HAVE_TRANSFORMERS = importlib.util.find_spec('transformers') is not None


def recorded(version):
    return json.loads((HERE / f'expected_output_{version}.json').read_text(encoding='utf-8'))


class WindowModelTests(unittest.TestCase):
    def test_model_reproduces_both_recordings(self):
        for version, fixed in [('5.27.0', False), ('5.27.1', True)]:
            for r in recorded(version)['runs']:
                n, k, s = r['batches_per_pass'], r['accum'], r['max_steps']
                self.assertEqual(r['sized'], step_values(n, k, s, sized=True, fixed=fixed))
                self.assertEqual(r['iterable'], step_values(n, k, s, sized=False, fixed=fixed), (version, n, k))

    def test_no_leak_when_windows_are_full(self):
        self.assertEqual(step_values(12, 4, 9, sized=False, fixed=False), [1.0] * 9)

    def test_one_doubled_step_per_pass_after_the_first(self):
        vals = step_values(10, 4, 20, sized=False, fixed=False)   # floor(10/4) = 2 steps per pass
        self.assertEqual(vals[:2], [1.0, 1.0])
        self.assertEqual(vals[2::2], [2.0] * 9)

    def test_model_rejects_fewer_batches_than_accum(self):
        with self.assertRaises(ValueError):
            step_values(3, 4, 5)


@unittest.skipUnless(HAVE_TRANSFORMERS, 'transformers not installed')
class TrainerTests(unittest.TestCase):
    def test_every_step_sees_one_window(self):
        import grad_probe
        version = md.version('transformers')
        r = grad_probe.probe(10, 4, 6)
        self.assertEqual(r['sized'], [1.0] * 6)
        if version == '5.27.0':
            self.assertEqual(r['iterable'], [1.0, 1.0, 2.0, 1.0, 2.0, 1.0])   # the leak
        else:
            self.assertEqual(r['iterable'], [1.0] * 6)


if __name__ == '__main__':
    unittest.main()
