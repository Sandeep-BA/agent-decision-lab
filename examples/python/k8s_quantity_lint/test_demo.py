"""Pin the parser cases from the article and each lint finding. Author: Sandeep Belgavi."""
import unittest
from decimal import Decimal
from demo import FINDINGS
from lint import lint_text
from mini_yaml import load_all
from quantity import QuantityError, integer_value, parse


class QuantityTests(unittest.TestCase):
    def test_article_table(self):
        self.assertEqual(parse("128m")[0], Decimal("0.128"))
        self.assertEqual(integer_value("128m"), 1)
        self.assertEqual(integer_value("128M"), 128_000_000)
        self.assertEqual(integer_value("128Mi"), 134_217_728)
        self.assertEqual(integer_value("1.5Gi"), 1_610_612_736)
        self.assertEqual(parse("1e3")[0], 1000)
        self.assertEqual(parse("1E")[0], Decimal("1e18"))

    def test_server_disagreements_with_python_client(self):
        for bad in ("1K", "1KB", "1ki", "1 Gi", "128mb", "1Gb"):
            with self.assertRaises(QuantityError, msg=bad):
                parse(bad)
        self.assertEqual(parse("0.1m")[0], Decimal("0.001"))  # rounded up, not 0.0001

    def test_decimal_binary_gap(self):
        self.assertAlmostEqual(1 - 128_000_000 / 134_217_728, 0.0463, places=4)
        self.assertAlmostEqual(1 - 1_000_000_000 / 2 ** 30, 0.0687, places=4)


class LintTests(unittest.TestCase):
    def rules(self, prefix):
        return sorted(f["rule"] for f in FINDINGS if f["at"].startswith(prefix))

    def test_catalogue_128m(self):
        self.assertEqual(self.rules("catalogue.yaml"), ["fractional-bytes"] * 2 + ["implausibly-small-memory"] * 2)

    def test_search_1g_beside_xmx1g(self):
        self.assertEqual(self.rules("search.yaml:Deployment"), ["decimal-suffix", "heap-at-or-above-limit"])
        self.assertEqual(self.rules("search.yaml:Pod"), ["sub-millicore-cpu"])

    def test_checkout_250k_and_request_above_limit(self):
        self.assertEqual(self.rules("checkout.json"), ["request-above-limit", "unknown-suffix"])

    def test_clean_manifest(self):
        text = "kind: Pod\nmetadata:\n  name: ok\nspec:\n  containers:\n    - name: a\n      resources:\n        requests:\n          memory: 256Mi\n        limits:\n          memory: 512Mi\n"
        self.assertEqual(lint_text(text, "ok.yaml"), [])

    def test_mini_yaml_rejects_unsupported(self):
        with self.assertRaises(ValueError):
            load_all("a: 1\n  - b\n")


if __name__ == "__main__":
    unittest.main()
