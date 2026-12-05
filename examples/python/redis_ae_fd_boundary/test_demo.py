"""Boundary behaviour of the model. Author: Sandeep Belgavi."""
import unittest
from ae_model import connect, EventLoop, AE_NONE, AE_READABLE, INITIAL_EVENT


class AeModelTests(unittest.TestCase):
    def test_old_bound_reads_past_array_at_powers_of_two(self):
        loop, _ = connect(4300)
        self.assertEqual(loop.out_of_bounds, [1024, 2048, 4096])
        self.assertEqual(loop.nevents, 8192)

    def test_fixed_bound_never_reads_past_array(self):
        loop, res = connect(9000, fixed=True)
        self.assertEqual(loop.out_of_bounds, [])
        self.assertTrue(all(v == "registered" for v in res.values()))

    def test_readable_stray_stops_growth(self):
        loop, res = connect(1100, stray=AE_READABLE)
        self.assertEqual(res[1023], "registered")
        self.assertTrue(all(res[fd] == "never_read" for fd in range(1024, 1100)))
        self.assertEqual(loop.nevents, INITIAL_EVENT)

    def test_upstream_unit_test_shape(self):
        loop = EventLoop(INITIAL_EVENT * 2, fixed=True)
        self.assertEqual(loop.get_file_events(INITIAL_EVENT, AE_READABLE), AE_NONE)
        self.assertEqual(loop.nevents, INITIAL_EVENT)

    def test_small_setsize_has_no_gap(self):
        loop, _ = connect(500, setsize=600)
        self.assertEqual(loop.out_of_bounds, [])


if __name__ == "__main__":
    unittest.main()
