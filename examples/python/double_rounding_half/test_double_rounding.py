"""Author: Sandeep Belgavi. The torch test is skipped when torch is not installed."""
import importlib.util
import math
import random
import struct
import unittest
import double_rounding as d

HAVE_TORCH = importlib.util.find_spec('torch') is not None


def packed_half(x):
    """struct packs a double to binary16 with a single rounding."""
    try:
        return struct.unpack('<e', struct.pack('<e', x))[0]
    except OverflowError:
        return math.copysign(math.inf, x)


class RoundingTest(unittest.TestCase):
    def test_direct_matches_struct_on_hard_inputs(self):
        rng = random.Random(3)
        for _ in range(2_000):
            k = rng.randrange(0, 31743)
            lo, hi = (struct.unpack('<e', struct.pack('<H', b))[0] for b in (k, k + 1))
            mid = (lo + hi) / 2
            for x in (mid, math.nextafter(mid, 0), math.nextafter(mid, math.inf)):
                self.assertEqual(float(d.direct(x, 'float16')), packed_half(x))
                self.assertEqual(d.via_odd(x, 'float16'), d.direct(x, 'float16'))

    def test_every_float16_midpoint_neighbour_is_wrong_half_the_time_through_float32(self):
        wrong = total = 0
        for k in range(1024, 3072):
            lo, hi = (struct.unpack('<e', struct.pack('<H', b))[0] for b in (k, k + 1))
            mid = (lo + hi) / 2
            for x in (math.nextafter(mid, 0), math.nextafter(mid, math.inf)):
                total += 1
                wrong += d.twice(x, 'float16') != d.direct(x, 'float16')
        self.assertEqual((wrong, total), (2048, 4096))

    def test_worked_cases(self):
        self.assertEqual(d.direct(1 + 2 ** -11 + 2 ** -40, 'float16'), 1 + 2 ** -10)
        self.assertEqual(d.twice(1 + 2 ** -11 + 2 ** -40, 'float16'), 1)
        self.assertEqual(d.direct(2 ** 24 + 2 ** 16 + 1, 'bfloat16'), 16908288)
        self.assertEqual(d.twice(2 ** 24 + 2 ** 16 + 1, 'bfloat16'), 16777216)
        self.assertEqual(float(d.direct(65520 - 2 ** -20, 'float16')), 65504)
        self.assertEqual(d.twice(65520 - 2 ** -20, 'float16'), math.inf)

    def test_rate_is_near_the_estimate(self):
        self.assertTrue(1 <= d.mismatches('float16', 100_000, 19) <= 15)

    @unittest.skipUnless(HAVE_TORCH, 'torch is not installed')
    def test_torch_2_16_matches_the_exact_result(self):
        import torch
        if tuple(int(p) for p in torch.__version__.split('+')[0].split('.')[:2]) < (2, 16):
            self.skipTest('needs torch 2.16')
        rng = random.Random(5)
        xs = [x for _, x, _ in d.CASES]
        for _ in range(2_000):
            m = 1 + (2 * rng.randrange(2 ** 10) + 1) * 2 ** -11
            xs += [m, math.nextafter(m, 0), math.nextafter(m, 4)]
        t = torch.tensor(xs, dtype=torch.float64)
        for fmt, dt in (('float16', torch.float16), ('bfloat16', torch.bfloat16)):
            self.assertEqual(t.to(dt).double().tolist(), [float(d.direct(x, fmt)) for x in xs])
            self.assertEqual(t.float().to(dt).double().tolist(), [float(d.twice(x, fmt)) for x in xs])


if __name__ == '__main__':
    unittest.main()
