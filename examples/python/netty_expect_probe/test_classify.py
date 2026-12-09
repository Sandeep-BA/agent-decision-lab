"""Tests for classify.py on the recorded probe output. Author: Sandeep Belgavi."""
import json
import unittest
from pathlib import Path

import classify as c

HERE = Path(__file__).parent


def recorded(v):
    return c.parse((HERE / "recorded" / f"result-{v}.txt").read_text(encoding="utf-8"))


class Recorded(unittest.TestCase):
    def test_4_2_21_delivers_the_hidden_request_in_all_three(self):
        p = recorded("4.2.21.Final")
        self.assertEqual([p[k]["status"] for k in "ABC"], [413, 417, 413])
        self.assertTrue(all(p[k]["smuggled_request_delivered"] for k in "ABC"))
        self.assertFalse(p["C"]["channel_open"], "closeOnExpectationFailed closes, but after delivering")
        self.assertFalse(p["C"]["connection_close_header"])
        self.assertTrue(p["D"]["forwards_userinfo"])
        self.assertFalse(c.verdict(p)["fixed"])

    def test_4_2_22_delivers_nothing_and_rejects_userinfo(self):
        p = recorded("4.2.22.Final")
        self.assertFalse(any(p[k]["smuggled_request_delivered"] for k in "ABC"))
        self.assertTrue(p["C"]["connection_close_header"])
        self.assertFalse(p["D"]["forwards_userinfo"])
        self.assertIn("StreamException", p["D"]["detail"])
        self.assertTrue(c.verdict(p)["fixed"])

    def test_parse_line(self):
        p = c.parse("netty=x\nA a: response=413 connClose=true inboundCount=0 open=false\n"
                    "B b: response=417 connClose=false inboundCount=0 open=true\n"
                    "C c: response=413 connClose=true inboundCount=0 open=false\n"
                    "D :authority userinfo -> rejected: StreamException: no\n")
        self.assertEqual(c.verdict(p)["expect_scenarios_that_smuggle"], [])

    def test_expected_output(self):
        got = [c.verdict(recorded(v)) for v in ("4.2.21.Final", "4.2.22.Final")]
        self.assertEqual(got, json.loads((HERE / "expected_output.json").read_text()))


if __name__ == "__main__":
    unittest.main()
