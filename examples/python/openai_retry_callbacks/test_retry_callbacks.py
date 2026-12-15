"""Tests for the openai-python retry callbacks. Author: Sandeep Belgavi.

Offline: the stub runs on 127.0.0.1. Skipped unless openai 3.69.0 or newer is installed.
Backoff delays include random jitter (0 to 25 percent off), so they are checked as ranges.
"""
import unittest

try:
    import openai
    VERSION = tuple(int(x) for x in openai.__version__.split(".")[:2])
except ImportError:
    VERSION = (0, 0)


@unittest.skipUnless(VERSION >= (3, 69), "needs openai>=3.69.0 (pip install -r requirements.txt)")
class RetryCallbackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import retry_callbacks
        cls.res = retry_callbacks.run_all()["scenarios"]

    def test_throttled_then_ok(self):
        r = self.res["throttled_then_ok"]
        self.assertEqual((r["result"], r["stub_hits"]), ("HTTP 200", 3))
        first, second = r["on_retry"]
        self.assertEqual((first["status"], first["delay_source"], first["planned_delay"]), (429, "retry-after-ms", 0.3))
        self.assertEqual((second["status"], second["delay_source"]), (503, "backoff"))
        self.assertTrue(0.75 <= second["planned_delay"] <= 1.0, second["planned_delay"])
        fin = r["on_call_finished"][0]
        self.assertEqual((fin["outcome"], fin["stop_reason"], fin["attempts_sent"], fin["retries_sent"]), ("success", "success", 3, 2))
        self.assertEqual(r["call_summary"]["total_wait"], fin["total_wait"])

    def test_long_retry_after_stops_at_once(self):
        r = self.res["long_retry_after"]
        self.assertEqual((r["stub_hits"], r["on_retry"]), (1, []))
        self.assertEqual(r["on_call_finished"][0]["stop_reason"], "retry_delay_exceeded")

    def test_server_says_no_retry(self):
        r = self.res["server_says_no_retry"]
        self.assertEqual((r["stub_hits"], r["on_call_finished"][0]["stop_reason"]), (1, "non_retryable"))

    def test_always_503_exhausts_retries(self):
        r = self.res["always_503"]
        self.assertEqual(r["stub_hits"], 3)
        self.assertEqual([x["delay_source"] for x in r["on_retry"]], ["backoff", "backoff"])
        self.assertTrue(0.375 <= r["on_retry"][0]["planned_delay"] <= 0.5)
        self.assertEqual(r["on_call_finished"][0]["stop_reason"], "retries_exhausted")

    def test_exceptions_carry_no_summary(self):
        for name in ("long_retry_after", "server_says_no_retry", "always_503"):
            self.assertFalse(self.res[name]["exception_has_call_summary"], name)


if __name__ == "__main__":
    unittest.main()
