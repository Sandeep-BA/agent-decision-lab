"""Expected outcomes for verdict parsing. Author: Sandeep Belgavi. Run: python -m unittest -v"""
import json
import unittest

import verdicts

try:
    from importlib.metadata import version
    import adk_parse
    ADK = version("google-adk")
except Exception:  # google-adk is optional
    ADK = None


class Verdicts(unittest.TestCase):
    def test_report(self):
        r = verdicts.report()
        self.assertEqual((r["substring"]["wrong"], r["substring"]["false_pass"], r["substring"]["false_fail"]), (12, 7, 5))
        self.assertEqual(r["substring"]["pass_rate"], 0.571)
        self.assertEqual(r["first_token"]["wrong"], 0)
        self.assertEqual(r["careful_reader"], {"pass_rate": 0.474, "unscored": 11})

    def test_first_token_rules(self):
        f = verdicts.first_token
        self.assertEqual([f("no - said yes"), f("**Yes**"), f("\u2018no\u2019"), f("yes, but no")], [0.0, 1.0, 0.0, 1.0])
        for v in ("[yes|no]", "yes/no", "yesterday", "nobody", "none", "maybe yes", ""):
            self.assertIsNone(f(v), v)

    def test_strict_json(self):
        s = verdicts.strict_json
        self.assertEqual([s('{"verdict": "yes"}'), s('{"verdict": "no"}')], [1.0, 0.0])
        for reply in ('{"verdict": "Yes"}', '{"verdict": "yes/no"}', "yes", '{"score": 1}', json.dumps({"verdict": None})):
            self.assertIsNone(s(reply), reply)

    def test_unscored_items_change_the_denominator(self):
        # Dropping unscorable items is a choice; report them, do not count them as passes or fails.
        sub = [verdicts.substring(v) for v, _ in verdicts.CORPUS]
        self.assertEqual(sub.count(None), 2)

    @unittest.skipIf(ADK is None, "google-adk not installed")
    def test_adk_parser(self):
        got = adk_parse.scores()
        wrong = sum(1 for (v, w), g in zip(verdicts.CORPUS, got) if g != w)
        self.assertEqual(wrong, 0 if ADK >= "2.17" else 12)


if __name__ == "__main__":
    unittest.main()
