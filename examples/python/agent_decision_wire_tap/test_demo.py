"""Wire tap behaviour. Author: Sandeep Belgavi."""
import threading
import time
import unittest
from wiretap import WireTap, simulate


class VirtualClockTests(unittest.TestCase):
    def test_drop_policy(self):
        r = simulate("drop")
        self.assertEqual((r["accepted"], r["dropped"], r["main_path_wait_ms"]), (21, 179, 0.0))

    def test_block_policy_takes_about_nine_seconds(self):
        r = simulate("block")
        self.assertEqual(r["dropped"], 0)
        self.assertAlmostEqual(r["burst_ms"], 8950.0, delta=1.0)


class ThreadedTapTests(unittest.TestCase):
    def test_stalled_observer_does_not_block_publish(self):
        gate = threading.Event()
        tap = WireTap([lambda r: gate.wait(5)], capacity=5)
        start = time.perf_counter()
        for i in range(100):
            tap.publish({"case": f"CASE-{i:04d}", "decision": "refund"})
        elapsed = time.perf_counter() - start
        gate.set()
        self.assertLess(elapsed, 1.0)
        self.assertGreaterEqual(tap.dropped, 90)

    def test_observer_cannot_mutate_caller_record(self):
        seen = threading.Event()
        def mutate(r):
            r["decision"] = "changed"
            seen.set()
        tap = WireTap([mutate])
        record = {"case": "CASE-0001", "decision": "refund"}
        tap.publish(record)
        self.assertTrue(seen.wait(2))
        self.assertEqual(record["decision"], "refund")

    def test_observer_failure_is_counted_not_raised(self):
        done = threading.Event()
        def boom(r):
            raise RuntimeError("observer down")
        tap = WireTap([boom, lambda r: done.set()])
        tap.publish({"case": "CASE-0002"})
        self.assertTrue(done.wait(2))
        self.assertEqual(tap.observer_failures, 1)


if __name__ == "__main__":
    unittest.main()
