"""Author: Sandeep Belgavi. No network access and no real API key."""
import unittest
from importlib.metadata import version
import stream_cost as s


class StreamCostTest(unittest.TestCase):
    def test_all_readers_return_the_same_text(self):
        p = s.body(300)
        self.assertEqual({s.drain(p), s.iterate(p), s.raw(p), s.list_join(300), s.attribute_append(300)}, {s.WORD * 300})

    def test_calls_grow_linearly_with_events(self):
        a, b = (s.calls(s.drain, s.body(n))[0] for n in (500, 1000))
        self.assertTrue(1.8 < b / a < 2.1, (a, b))

    def test_nested_construction_is_gone_in_3_74_1(self):
        built = s.calls(s.drain, s.body(500))[1]
        per_delta = built / 500
        if tuple(int(x) for x in version('openai').split('.')[:3]) >= (3, 74, 1):
            self.assertLess(per_delta, 2)
        else:
            self.assertGreater(per_delta, 5)

    def test_copied_bytes_quadruple_when_length_doubles(self):
        self.assertAlmostEqual(s.copied_bytes(20_000) / s.copied_bytes(10_000), 4, places=3)


if __name__ == '__main__':
    unittest.main()
