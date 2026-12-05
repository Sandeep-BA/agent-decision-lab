"""End rules for in-flight work. Author: Sandeep Belgavi."""
import asyncio, os, unittest
os.environ.setdefault("PYDANTIC_AI_NO_BANNER", "1")
import pydantic_ai
from demo import scenario


class InFlightTests(unittest.TestCase):
    def test_version_pinned(self):
        self.assertEqual(pydantic_ai.__version__, "2.79.0")

    def test_plain_task_outlives_run(self):
        r = asyncio.run(scenario("plain_task"))
        self.assertFalse(r["at_return"]["task_done_at_return"])

    def test_drain_waits(self):
        r = asyncio.run(scenario("drain"))
        self.assertTrue(r["elapsed_ge_0_3s"])
        self.assertTrue(r["at_return"]["finished"])

    def test_cancel_cancels(self):
        r = asyncio.run(scenario("cancel"))
        self.assertTrue(r["at_return"]["cancelled"])
        self.assertFalse(r["at_return"]["finished"])


if __name__ == "__main__":
    unittest.main()
