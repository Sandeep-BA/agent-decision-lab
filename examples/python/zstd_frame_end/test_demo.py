"""Boundary-length tests: always decode what you encoded. Author: Sandeep Belgavi."""
import os, unittest
from pathlib import Path
from demo import RESULTS
from toy_encoder import TruncatedSource, decode, encode_end_loop, encode_single_end_then_flush

JAVA = Path(__file__).parent / "java"


class FrameEndTests(unittest.TestCase):
    def test_single_call_fails_exactly_at_block_multiples(self):
        for block in (4, 16, 128):
            for n in range(0, 6 * block + 2):
                data = os.urandom(n)
                if n and n % block == 0:
                    with self.assertRaises(TruncatedSource, msg=(block, n)):
                        decode(encode_single_end_then_flush(data, block))
                else:
                    self.assertEqual(decode(encode_single_end_then_flush(data, block)), data)

    def test_end_loop_passes_for_every_length(self):
        for block in (4, 16, 128):
            for n in range(0, 6 * block + 2):
                data = os.urandom(n)
                self.assertEqual(decode(encode_end_loop(data, block)), data)

    def test_demo_table(self):
        broken = [r["bytes"] for r in RESULTS if r["single_end_then_flush"] != "decodes"]
        self.assertEqual(broken, [131072, 262144, 393216])
        self.assertTrue(all(r["end_loop"] == "decodes" for r in RESULTS))

    def test_recorded_java_results_match_the_article(self):
        old = (JAVA / "result-12.1.15.txt").read_text().splitlines()
        new = (JAVA / "result-12.1.16.txt").read_text().splitlines()
        failing = sorted({int(l.split()[0].split("=")[1]) for l in old if "Truncated source" in l})
        self.assertEqual(failing, [131072, 262144, 393216])
        self.assertTrue(all("decoded OK" in l for l in new))
        self.assertEqual(len(new), 12)


if __name__ == "__main__":
    unittest.main()
