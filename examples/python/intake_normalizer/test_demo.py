"""Fixture, property and contract tests for the intake normalizer. Author: Sandeep Belgavi."""
import random, unittest
from fixtures import ACCOUNTS, EMAIL, MESSAGES
from normalizer import InvalidMessage, current_email_text, normalize, order_refs
from demo import RESULTS


class NormalizerTests(unittest.TestCase):
    def test_email_drops_quote_and_signature(self):
        c = RESULTS[0]["case"]
        self.assertEqual((c["order_refs"], c["order_ref_status"]), (["ORD-55102"], "single"))
        self.assertEqual(c["received_at"], "2026-12-07T04:10:00+00:00")
        self.assertNotIn("ORD-41877", c["body_text"])
        self.assertNotIn("Geetha", c["body_text"])
        self.assertTrue(RESULTS[0]["order_tools_allowed"])

    def test_chat_is_ambiguous_and_blocked(self):
        c = RESULTS[1]["case"]
        self.assertEqual((c["order_refs"], c["order_ref_status"]), (["ORD-55190", "ORD-55191"], "ambiguous"))
        self.assertNotIn("vip", c)
        self.assertNotIn("Hello", c["body_text"])
        self.assertFalse(RESULTS[1]["order_tools_allowed"])

    def test_form_does_not_prefix_a_typed_number(self):
        c = RESULTS[2]["case"]
        self.assertEqual((c["order_refs"], c["order_ref_status"], c["customer_ref"]), ([], "none", "ACC-1003"))
        self.assertFalse(RESULTS[2]["order_tools_allowed"])

    def test_naive_extractor_contrast(self):
        self.assertEqual([r["naive_last_order"] for r in RESULTS], ["ORD-41877", "ORD-55191", None])

    def test_unknown_transport_is_invalid(self):
        with self.assertRaises(InvalidMessage):
            normalize("sms", "text/plain", "hello", "CASE-9299", ACCOUNTS)

    def test_email_without_date_is_invalid(self):
        raw = EMAIL.replace("Date: Mon, 07 Dec 2026 09:40:00 +0530\n", "")
        with self.assertRaises(InvalidMessage):
            normalize("smtp", "text/plain", raw, "CASE-9298", ACCOUNTS)

    def test_property_no_quoted_lines_survive(self):
        rng = random.Random(7)
        for _ in range(300):
            lines = ["Please help with ORD-%05d." % rng.randrange(100000)]
            for _ in range(rng.randrange(6)):
                lines.append(rng.choice(["> old text ORD-12345", ">> older", "plain line", ""]))
            if rng.random() < 0.5:
                lines += ["-- ", "Signature ORD-99999"]
            body = current_email_text("\n".join(lines))
            self.assertFalse(any(l.startswith(">") for l in body.splitlines()))
            self.assertNotIn("ORD-99999", body)

    def test_order_ref_statuses(self):
        self.assertEqual(order_refs("ORD-12345 and ORD-12345"), (("ORD-12345",), "single"))
        self.assertEqual(order_refs("ORD-1234"), ((), "none"))

    def test_every_case_validates(self):
        for case_id, transport, ctype, raw in MESSAGES:
            normalize(transport, ctype, raw, case_id, ACCOUNTS)


if __name__ == "__main__":
    unittest.main()
