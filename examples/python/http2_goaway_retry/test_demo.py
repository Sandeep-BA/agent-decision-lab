"""GOAWAY classification. Author: Sandeep Belgavi."""
import unittest
from demo import RESULT


class GoawayTests(unittest.TestCase):
    def test_last_stream_and_streams(self):
        self.assertEqual(RESULT["client_stream_ids"], [1, 3, 5, 7])
        self.assertEqual(RESULT["goaway_last_stream_id"], 3)

    def test_classification(self):
        c = RESULT["classification"]
        self.assertTrue(c[5].startswith("not processed") and c[7].startswith("not processed"))
        self.assertTrue(c[1].startswith("may have been") and c[3].startswith("may have been"))

    def test_no_new_streams_after_goaway(self):
        self.assertEqual(RESULT["new_stream_after_goaway"], "ProtocolError")


if __name__ == "__main__":
    unittest.main()
