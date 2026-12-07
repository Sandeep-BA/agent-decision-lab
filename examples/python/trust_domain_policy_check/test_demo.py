"""Pin the predicted behaviour of each rule shape. Author: Sandeep Belgavi."""
import unittest
from demo import FINDINGS


def find(name):
    hits = [f for f in FINDINGS if f["policy"].endswith("/" + name)]
    assert len(hits) == 1, (name, hits)
    return hits[0]


class ScanTests(unittest.TestCase):
    def test_article_deny_never_matched(self):
        f = find("checkout-deny-outside-domain")
        self.assertEqual((f["enforced_by"], f["before_fix"], f["after_fix"]), ("ztunnel", "never matches: the rule denies nothing", "enforced as written"))

    def test_article_allow_admitted_other_domains(self):
        self.assertTrue(find("checkout-allow-orders")["before_fix"].startswith("admits callers outside"))

    def test_deny_with_other_fields_denies_more(self):
        self.assertTrue(find("catalogue-deny-partner-search")["before_fix"].startswith("denies more than intended"))

    def test_allow_trust_domain_only_never_matched(self):
        self.assertEqual(find("catalogue-allow-own-domain")["before_fix"], "never matches: intended callers are not allowed")

    def test_conditions(self):
        self.assertEqual(find("returns-deny-condition")["before_fix"], "never matches: the rule denies nothing")
        self.assertEqual(find("returns-allow-condition")["before_fix"], "rule omitted: more restrictive than requested")

    def test_unexpressible_after_fix(self):
        self.assertEqual(find("reviews-allow-wildcard-principals")["after_fix"], "cannot be expressed: rule omitted")
        self.assertTrue(find("reviews-deny-odd-wildcard")["after_fix"].startswith("cannot be expressed: may deny more"))

    def test_waypoint_policy_not_affected(self):
        f = find("payments-waypoint-policy")
        self.assertEqual((f["enforced_by"], f["affected"]), ("waypoint", False))

    def test_policies_without_trust_domains_are_not_reported(self):
        self.assertFalse([f for f in FINDINGS if "search-allow-namespace" in f["policy"]])
        self.assertEqual(len(FINDINGS), 9)


if __name__ == "__main__":
    unittest.main()
