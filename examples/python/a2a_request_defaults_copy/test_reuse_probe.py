"""Tests for the a2a-python request reuse probe. Author: Sandeep Belgavi.

Run in an environment with a2a-sdk installed. The assertions depend on the installed
version: 1.4.1 or later must keep each client's defaults on its own copy; 1.4.0 is
expected to show the leak recorded in recorded_1.4.0.json.
"""
import asyncio
import importlib.metadata
import json
import unittest
from pathlib import Path

import reuse_probe

VERSION = tuple(int(x) for x in importlib.metadata.version("a2a-sdk").split(".")[:3])


class ReuseProbeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = asyncio.run(reuse_probe.main())
        cls.calls = cls.result["calls"]

    def test_first_client_sends_its_own_settings(self):
        first = self.calls[0]
        self.assertTrue(first["sent_return_immediately"])
        self.assertEqual(first["sent_accepted_output_modes"], ["text/plain"])

    @unittest.skipUnless(VERSION >= (1, 4, 1), "fixed behaviour needs a2a-sdk 1.4.1 or later")
    def test_each_client_sends_its_own_defaults(self):
        second = self.calls[1]
        self.assertFalse(second["sent_return_immediately"])
        self.assertEqual(second["sent_accepted_output_modes"], ["application/json"])

    @unittest.skipUnless(VERSION >= (1, 4, 1), "fixed behaviour needs a2a-sdk 1.4.1 or later")
    def test_caller_request_is_never_changed(self):
        self.assertTrue(all(not c["caller_request_has_configuration_after"] for c in self.calls))
        self.assertTrue(all(not c["caller_request_is_object_sent"] for c in self.calls))

    @unittest.skipUnless(VERSION == (1, 4, 0), "the leak is specific to a2a-sdk 1.4.0")
    def test_leak_on_1_4_0(self):
        second = self.calls[1]
        self.assertTrue(second["sent_return_immediately"])
        self.assertEqual(second["sent_accepted_output_modes"], ["text/plain"])
        self.assertTrue(all(c["caller_request_is_object_sent"] for c in self.calls))

    def test_matches_recording_for_this_version(self):
        recorded = Path(__file__).with_name(f"recorded_{'.'.join(map(str, VERSION))}.json")
        if not recorded.exists():
            self.skipTest(f"no recording for a2a-sdk {VERSION}")
        self.assertEqual(self.calls, json.loads(recorded.read_text(encoding="utf-8"))["calls"])


if __name__ == "__main__":
    unittest.main()
