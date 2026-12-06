"""Function responses must carry the call id. Author: Sandeep Belgavi."""
import importlib.util, unittest
from pairing import pair_by_id

HAVE_SDK = importlib.util.find_spec("google.genai") is not None


class PairingTests(unittest.TestCase):
    def test_pair_by_id(self):
        out = pair_by_id([("call_b", "order_status"), ("call_a", "order_status")], {"call_a": {"result": "shipped"}, "call_b": {"result": "packing"}})
        self.assertEqual([o["id"] for o in out], ["call_b", "call_a"])
        self.assertEqual(out[0]["response"], {"result": "packing"})

    def test_missing_id_fails_loudly(self):
        with self.assertRaises(ValueError):
            pair_by_id([(None, "order_status")], {})

    @unittest.skipUnless(HAVE_SDK, "google-genai not installed")
    def test_sdk_probe(self):
        from probe import RESULT
        version = tuple(int(x) for x in RESULT["genai"].split(".")[:2])
        ids = [r["id"] for r in RESULT["responses"]]
        if version >= (3, 7):
            self.assertEqual(ids, ["call_a", "call_b"])
        else:
            self.assertEqual(ids, [None, None])


if __name__ == "__main__":
    unittest.main()
