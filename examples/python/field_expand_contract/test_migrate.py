"""Tests for the expand-and-contract example. Author: Sandeep Belgavi."""
import json, pathlib, unittest
import migrate as m

class MigrateTests(unittest.TestCase):
    def test_expected_output(self):
        exp = json.loads(pathlib.Path(__file__).with_name("expected_output.json").read_text())
        self.assertEqual(json.loads(json.dumps({"calendar": m.scenario("calendar"), "drained": m.scenario("drained")})), exp)
    def test_split(self):
        self.assertEqual(m.split_contact("Geetha@Example.com"), ("geetha@example.com", None))
        self.assertEqual(m.split_contact("+91 98450 00001"), (None, "+919845000001"))
        self.assertEqual(m.split_contact("call me"), (None, None))
    def test_calendar_contract_rejects_approved_calls(self):
        r = m.scenario("calendar")
        self.assertEqual([c for c, _ in r["rejected_after_contract"]], ["CASE-6210", "CASE-6211"])
        self.assertNotIn("CASE-6210", r["reads"])
    def test_drained_contract_keeps_every_write(self):
        r = m.scenario("drained")
        self.assertEqual(r["rejected_after_contract"], [])
        self.assertEqual(r["reads"]["CASE-6211"], {"contact_email": None, "contact_phone": "+919845000002"})
    def test_pinned_session_is_counted(self):
        self.assertIn(("CASE-6205", "expanded"), m.scenario("drained")["old_shape_writes"])
    def test_dual_write_keeps_old_readers_working(self):
        s = m.Store(); s.expand(); s.update_contact("CASE-1", {"contact_email": "a@b.co"})
        self.assertEqual(s.read_contact("CASE-1"), {"contact": "a@b.co"})

if __name__ == "__main__":
    unittest.main()
