"""Author: Sandeep Belgavi. A rejected call must not run when another call to the same tool gets always_approve."""
import asyncio
import importlib.metadata as md
import json
import unittest
from pathlib import Path

HERE = Path(__file__).parent


def recorded(v):
    return json.loads((HERE / f"recorded-openai-agents-{v}.json").read_text(encoding="utf-8"))


class Recorded(unittest.TestCase):
    def test_0_26_0_ran_the_rejected_credit_when_the_rejection_came_first(self):
        r = recorded("0.26.0")
        self.assertEqual(r["reject_then_always"]["executed"], ["CASE-7101", "CASE-7102"])
        self.assertEqual(r["always_then_reject"]["executed"], ["CASE-7102"])

    def test_0_26_1_keeps_the_rejection_in_both_orders(self):
        r = recorded("0.26.1")
        for k in ("reject_then_always", "always_then_reject"):
            self.assertEqual(r[k]["executed"], ["CASE-7102"], k)
        for k in ("reject_then_always_plus_later_call", "always_then_reject_plus_later_call"):
            self.assertEqual(r[k]["executed"], ["CASE-7102", "CASE-7103"], k)


try:
    VERSION = md.version("openai-agents")
except md.PackageNotFoundError:
    VERSION = None


@unittest.skipIf(VERSION is None, "pip install -r requirements.txt for the live scripted run")
class Live(unittest.TestCase):
    def test_installed_version_matches_its_recording(self):
        import example
        got = {}
        for order in ("reject_then_always", "always_then_reject"):
            got[order] = asyncio.run(example.scenario(order, False))
        rec = recorded(VERSION) if (HERE / f"recorded-openai-agents-{VERSION}.json").exists() else recorded("0.26.1")
        for order in got:
            self.assertEqual(got[order]["executed"], rec[order]["executed"], order)


if __name__ == "__main__":
    unittest.main()
