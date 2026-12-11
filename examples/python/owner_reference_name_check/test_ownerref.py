"""Tests for the owner-reference name checks. Author: Sandeep Belgavi."""
import json, pathlib, unittest
import ownerref as m

class Tests(unittest.TestCase):
    def test_expected_output(self):
        self.assertEqual(json.loads(json.dumps(m.report())), json.loads(pathlib.Path(__file__).with_name("expected_output.json").read_text()))
    def test_rule_matches_apimachinery(self):
        self.assertEqual(m.is_path_segment_name("orders-7f9c"), [])
        self.assertEqual(m.is_path_segment_name(".."), ["may not be '..'"])
        self.assertEqual(m.is_path_segment_name("a/b%c"), ["may not contain '/'", "may not contain '%'"])
        self.assertEqual(m.is_path_segment_name(""), [])  # documented gap: empty names are not checked
    def test_slash_name_reaches_proxy_subresource(self):
        p = m.lookup_path("bookstore", "pods", "web-0/proxy/")
        self.assertEqual(m.classify(p), "proxy subresource of pods/web-0")
    def test_dotdot_climbs_to_namespace(self):
        self.assertEqual(m.classify(m.lookup_path("bookstore", "configmaps", "..")), "namespace bookstore itself")
    def test_admission_and_client_rule_agree_on_nonempty_names(self):
        for _, n in m.NAMES:
            if n:
                self.assertEqual(m.admission_allows([n]), not m.is_path_segment_name(n), n)
    def test_audit_filter(self):
        hits = m.gc_proxy_requests(m.AUDIT)
        self.assertEqual([(h["resource"], h["name"]) for h in hits], [("pods", "web-0")])

if __name__ == "__main__":
    unittest.main()
