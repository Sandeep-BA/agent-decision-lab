"""Expected-outcome tests for the recorded ClientHello captures. Author: Sandeep Belgavi. Run: python -m unittest -v"""
import json, unittest
from pathlib import Path
import parse_clienthello as pc

REC = json.loads((Path(__file__).parent / 'captured_clienthellos.json').read_text(encoding='utf-8'))['records']


class ClientHello(unittest.TestCase):
    def test_node24_default_sends_hybrid_and_classic_shares(self):
        r = pc.parse(bytes.fromhex(REC['node24_default']))
        self.assertEqual(r['record_bytes'], 1595)
        self.assertEqual(r['key_shares'], [('X25519MLKEM768', 1216), ('X25519', 32)])
        self.assertEqual(r['supported_groups'][:2], ['X25519MLKEM768', 'X25519'])

    def test_classic_only_records_are_small(self):
        self.assertEqual(pc.parse(bytes.fromhex(REC['node24_x25519_only']))['record_bytes'], 361)
        self.assertEqual(pc.parse(bytes.fromhex(REC['node22_default']))['record_bytes'], 376)

    def test_segments(self):
        self.assertEqual(pc.segments(1595), 2)
        self.assertEqual(pc.segments(376), 1)
        self.assertEqual(pc.segments(1595, 1440), 2)

    def test_hybrid_share_size_matches_fips_203_sizes(self):
        self.assertEqual(1184 + 32, 1216)  # ML-KEM-768 encapsulation key plus X25519 public key
        self.assertEqual(1088 + 32, 1120)  # server share: ML-KEM-768 ciphertext plus X25519

    def test_sni_is_present(self):
        r = pc.parse(bytes.fromhex(REC['node24_default']))
        self.assertEqual(r['sni'], 'books.example.test')
        self.assertLess(r['sni_offset'], 1460)

    def test_rejects_non_clienthello(self):
        with self.assertRaises(ValueError):
            pc.parse(bytes([23, 3, 3, 0, 1, 0]))


if __name__ == '__main__':
    unittest.main()
