"""Expected outcomes for the combining-mark example. Author: Sandeep Belgavi. Run: python -m unittest -v"""
import asyncio
import re
import unicodedata
import unittest

import tokens

try:
    from importlib.metadata import version
    import adk_memory
    ADK = version("google-adk")
except Exception:  # google-adk is optional
    ADK = None


class Tokens(unittest.TestCase):
    def test_marks_are_not_word_characters_for_re(self):
        for mark in ("\u094d", "\u0947", "\u093e", "\u0ccd", "\u0300"):
            self.assertIsNone(re.fullmatch(r"\w", mark), hex(ord(mark)))
            self.assertEqual(unicodedata.category(mark)[0], "M")

    def test_fragments(self):
        self.assertEqual(tokens.regex_w("किताब"), {"क", "त", "ब"})
        self.assertEqual(tokens.regex_w("ಕನ್ನಡ"), {"ಕನ", "ನಡ"})
        self.assertEqual(tokens.with_marks("किताब ಕನ್ನಡ ọ̀rọ̀"), {"किताब", "ಕನ್ನಡ", unicodedata.normalize("NFC", "ọ̀rọ̀")})

    def test_orphan_mark_starts_no_word(self):
        self.assertEqual(tokens.with_marks("\u0301abc \ufe0f"), {"abc"})

    def test_search_table(self):
        rows = {r["query"]: r for r in tokens.table()}
        self.assertEqual(rows["किताब"]["regex_w"], ["CASE-8101", "CASE-8104"])
        self.assertEqual(rows["नमस्ते"]["regex_w"], ["CASE-8101", "CASE-8104"])
        self.assertEqual(sum(r["regex_w_wrong"] for r in rows.values()), 2)
        self.assertEqual(sum(r["with_marks_wrong"] for r in rows.values()), 0)

    def test_decomposed_query_matches_after_nfc(self):
        self.assertEqual(tokens.search(tokens.with_marks, "cafe\u0301"), ["CASE-8106"])

    @unittest.skipIf(ADK is None, "google-adk not installed")
    def test_adk_search(self):
        got = asyncio.run(adk_memory.run())
        wrong = sum(len(set(got[q]) ^ set(tokens.EXPECTED[q])) for q in tokens.QUERIES)
        self.assertEqual(wrong, 0 if ADK >= "2.17" else 3)


if __name__ == "__main__":
    unittest.main()
