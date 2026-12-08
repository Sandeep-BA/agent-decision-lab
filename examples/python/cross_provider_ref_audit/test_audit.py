"""Tests for the crossProviderNamespaces audit. Author: Sandeep Belgavi."""
import json
import unittest
from pathlib import Path

from audit import allowed, audit, upgrade_breaks

HERE = Path(__file__).parent
DATA = json.loads((HERE / "resources.json").read_text(encoding="utf-8"))


class CrossProviderAudit(unittest.TestCase):
    def test_expected_output_matches(self):
        import io, contextlib
        from audit import main
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            main(["audit.py"])
        expected = json.loads((HERE / "expected_output.json").read_text(encoding="utf-8"))
        self.assertEqual(json.loads(buf.getvalue()), expected)

    def test_semantics_table(self):
        self.assertTrue(allowed(None, "storefront", fixed=True))
        self.assertTrue(allowed([], "storefront", fixed=False))      # the bug: [] decoded to nil
        self.assertFalse(allowed([], "storefront", fixed=True))
        self.assertTrue(allowed(["traefik"], "traefik", fixed=True))
        self.assertFalse(allowed(["traefik"], "storefront", fixed=False))

    def test_empty_list_breaks_three_routes(self):
        breaks = upgrade_breaks(DATA["resources"], [])
        self.assertEqual(sorted(b["name"] for b in breaks), ["cases", "catalog", "dashboard"])

    def test_unset_and_listed_do_not_change(self):
        self.assertEqual(upgrade_breaks(DATA["resources"], None), [])
        self.assertEqual(upgrade_breaks(DATA["resources"], ["traefik"]), [])

    def test_operator_only_rejects_team_routes(self):
        rejected = [r for r in audit(DATA["resources"], ["traefik"], fixed=True) if not r["allowed"]]
        self.assertEqual(sorted(r["name"] for r in rejected), ["cases", "catalog"])

    def test_plain_references_ignored(self):
        rows = audit([{"namespace": "orders", "kind": "IngressRoute", "name": "orders", "refs": ["orders-api"]}], [], True)
        self.assertEqual(rows, [])


if __name__ == "__main__":
    unittest.main()
