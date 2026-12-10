"""Tests for escaping terminal controls. Author: Sandeep Belgavi."""
import unittest

from escape import SAMPLES, dangerous_sequences, escape_controls, for_console


class EscapeTests(unittest.TestCase):
    def test_no_raw_controls_survive(self):
        for name, text in SAMPLES.items():
            out = escape_controls(text)
            self.assertFalse(any(ord(c) < 32 and c not in "\t\n" for c in out), name)
            self.assertFalse(any(0x7f <= ord(c) <= 0x9f for c in out), name)

    def test_tabs_newlines_and_unicode_kept(self):
        self.assertEqual(escape_controls("a\tb\nc é"), "a\tb\nc é")
        self.assertEqual(escape_controls("x\r\ny"), "x\ny")

    def test_escape_is_visible(self):
        self.assertEqual(escape_controls("triage\x1b[2J"), "triage\\x1b[2J")
        self.assertEqual(escape_controls("no\ryes"), "no\\x0dyes")

    def test_detection_names_sequences(self):
        self.assertIn("OSC (title, hyperlink, clipboard)", dangerous_sequences(SAMPLES["OSC 8 hyperlink in tool output"]))
        self.assertIn("bare carriage return (overwrite the line)", dangerous_sequences(SAMPLES["carriage return hides a prefix"]))
        self.assertEqual(dangerous_sequences(SAMPLES["tab and newline stay"]), [])

    def test_for_console_encodes_structures(self):
        self.assertEqual(for_console("tool", {"note": "a\x07b"}), 'tool: {"note": "a\\u0007b"}')


if __name__ == "__main__":
    unittest.main()
