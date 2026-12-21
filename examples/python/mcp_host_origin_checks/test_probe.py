"""Expected outcomes for both SDK versions. Author: Sandeep Belgavi.

Run with the interpreter of the environment you want to check: python -m unittest -v
"""
import asyncio
import unittest
from importlib.metadata import version

import probe

V23 = {"plain local": 200, "no origin": 200, "upper-case host": 421, "upper-case origin": 403,
       "non-numeric port": 200, "empty port": 200, "foreign host": 421, "foreign origin": 403,
       "two hosts, allowed first": 200, "two hosts, foreign first": 421,
       "two origins, allowed first": 200, "extension origin": 403}
V24 = {**V23, "upper-case host": 200, "upper-case origin": 200, "non-numeric port": 421, "empty port": 421,
       "two hosts, allowed first": 421, "two origins, allowed first": 403, "extension origin": 200}


class HostOriginChecks(unittest.TestCase):
    def setUp(self):
        self.rows = {r["case"]: r["status"] for r in asyncio.run(probe.run())}
        self.sdk = version("mcp")

    def test_matches_the_table_of_this_version(self):
        want = V24 if self.sdk >= "2.4" else V23
        self.assertEqual(self.rows, want)

    def test_foreign_values_are_always_rejected(self):
        for case in ("foreign host", "foreign origin", "two hosts, foreign first"):
            self.assertNotEqual(self.rows[case], 200, case)

    def test_disabled_protection_accepts_everything(self):
        off = probe.TransportSecuritySettings(enable_dns_rebinding_protection=False)
        rows = asyncio.run(probe.run(off))
        self.assertTrue(all(r["status"] == 200 for r in rows))

    @unittest.skipUnless(version("mcp") >= "2.4", "validate_origin exists from 2.4.0")
    def test_validate_origin_false_skips_only_origin(self):
        s = probe.TransportSecuritySettings(allowed_hosts=["localhost:*"], validate_origin=False)
        rows = {r["case"]: r["status"] for r in asyncio.run(probe.run(s))}
        self.assertEqual(rows["foreign origin"], 200)
        self.assertEqual(rows["foreign host"], 421)


if __name__ == "__main__":
    unittest.main()
