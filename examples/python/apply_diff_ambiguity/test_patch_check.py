"""Tests for the patch placement check. Author: Sandeep Belgavi."""
import importlib.metadata
import unittest

from patch_check import PATCH, SOURCE, enclosing, headers, misplaced

try:
    from agents.apply_diff import apply_diff
    VERSION = tuple(int(x) for x in importlib.metadata.version("openai-agents").split(".")[:2])
except ImportError:
    apply_diff, VERSION = None, (0, 0)

LINES = SOURCE.splitlines()


def edit(line: int, text: str) -> str:
    out = list(LINES)
    out[line - 1] = text
    return "\n".join(out) + "\n"


class CheckTests(unittest.TestCase):
    def test_headers_and_enclosing(self):
        self.assertEqual(headers(PATCH), ["def audit():", "def approve():"])
        self.assertEqual(enclosing(LINES, 11), "def reject():")

    def test_wrong_function_is_reported(self):
        self.assertEqual(misplaced(SOURCE, edit(12, '    status = "approved"'), PATCH), [(12, "def reject():")])

    def test_right_function_is_accepted(self):
        self.assertEqual(misplaced(SOURCE, edit(22, '    status = "approved"'), PATCH), [])

    def test_the_check_cannot_tell_twins_apart(self):
        # Line 2 belongs to the first approve(), line 22 to the last one; the header text is the same.
        self.assertEqual(misplaced(SOURCE, edit(2, '    status = "approved"'), PATCH), [])

    @unittest.skipUnless((0, 0) < VERSION < (0, 29), "needs openai-agents before 0.29")
    def test_old_version_edits_reject(self):
        self.assertEqual(misplaced(SOURCE, apply_diff(SOURCE, PATCH), PATCH), [(12, "def reject():")])

    @unittest.skipUnless(VERSION >= (0, 29), "needs openai-agents 0.29 or newer")
    def test_new_version_refuses(self):
        with self.assertRaisesRegex(ValueError, "Ambiguous anchor"):
            apply_diff(SOURCE, PATCH)


if __name__ == "__main__":
    unittest.main()
