"""Tests for the Json[...] content-type probe. Author: Sandeep Belgavi.

Needs the pinned packages in requirements.txt. The expected statuses were recorded with fastapi 0.165.2;
the version test fails first if a different FastAPI is installed, so a behaviour change is noticed.
"""
import json
import unittest
import warnings
from pathlib import Path

warnings.filterwarnings("ignore", category=DeprecationWarning)

try:
    from probe import run  # noqa: E402
except ImportError as exc:  # fastapi not installed: see requirements.txt
    raise unittest.SkipTest(f"needs the pinned packages in requirements.txt ({exc})")

HERE = Path(__file__).parent


class JsonContentType(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = run()
        cls.status = {r["probe"]: r["status"] for r in cls.result["rows"]}

    def test_pinned_versions(self):
        self.assertEqual(self.result["versions"], {"fastapi": "0.165.2", "pydantic": "2.14.4", "starlette": "1.10.0"})

    def test_expected_output_matches(self):
        expected = json.loads((HERE / "expected_output.json").read_text(encoding="utf-8"))
        self.assertEqual(self.result, expected)

    def test_typed_body_requires_json_content_type(self):
        self.assertEqual([self.status["typed body, application/json"], self.status["typed body, text/plain"],
                          self.status["typed body, no content type"]], [200, 422, 422])

    def test_json_wrapper_inverts_the_check(self):
        self.assertEqual(self.status["Json[Note] body, text/plain"], 200)
        self.assertEqual(self.status["Json[Note] body, no content type"], 200)
        self.assertEqual(self.status["Json[Note] body, application/json object"], 422)

    def test_form_field_accepts_plain_forms(self):
        self.assertEqual(self.status["Json[Note] form field, urlencoded"], 200)
        self.assertEqual(self.status["Json[Note] form field, multipart"], 200)

    def test_origin_guard(self):
        self.assertEqual(self.status["guarded form, other origin"], 403)
        self.assertEqual(self.status["guarded form, own origin"], 200)

    def test_scanner_finds_every_json_param(self):
        self.assertEqual(sorted(p for p, _, _ in self.result["json_params"]),
                         ["/cases/note-form", "/cases/note-form-guarded", "/cases/note-json"])


if __name__ == "__main__":
    unittest.main()
