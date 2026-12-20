"""Author: Sandeep Belgavi. Run with: python -m unittest -v"""
import socket
import unittest

from lists import address_key, allowed, blocked, check, loose_ipv4, odd_spelling

SPELLINGS = ['127.0.0.1', '127.1', '127.0.1', '2130706433', '0x7f.0.0.1', '0x7f.1', '0177.0.0.1', '0x7f000001',
             '[::ffff:127.0.0.1]', '[::ffff:7f00:1]', '127.0.0.1.']


class Lists(unittest.TestCase):
    def test_one_entry_blocks_every_spelling(self):
        for s in SPELLINGS:
            self.assertTrue(blocked(s, ['127.0.0.1']), s)
        for s in ['::1', '[0::1]', '[0:0:0:0:0:0:0:1]', '[::1%25lo0]']:
            self.assertTrue(blocked(s, ['::1']), s)

    def test_an_odd_entry_blocks_the_plain_address(self):
        self.assertTrue(blocked('127.0.0.1', ['127.1']))

    def test_allow_list_matches_only_the_reviewed_text(self):
        self.assertEqual([s for s in SPELLINGS if allowed(s, ['127.0.0.1'])], ['127.0.0.1', '127.0.0.1.'])

    def test_same_reading_as_the_c_library(self):
        for s in SPELLINGS[:8] + ['010.0.0.1', '1.2.3', '1.2.65535', '0x0a.1']:
            self.assertEqual(loose_ipv4(s), socket.inet_ntoa(socket.inet_aton(s)), s)

    def test_not_addresses(self):
        for s in ['books.example', '1.2.3.4.5', '256.1.1.1', '08.1.1.1', '4294967296', '1..2', '']:
            self.assertIsNone(loose_ipv4(s), s)

    def test_two_readers_disagree_about_a_leading_zero(self):
        self.assertEqual((loose_ipv4('010.0.0.1'), loose_ipv4('010.0.0.1', octal=False)), ('8.0.0.1', '10.0.0.1'))
        self.assertTrue(odd_spelling('010.0.0.1'))

    def test_odd_spelling_leaves_names_and_plain_addresses_alone(self):
        self.assertEqual([odd_spelling(s) for s in ['books.example', '8.8.8.8', '::1', '[2001:db8::1]']], [False] * 4)
        self.assertTrue(all(odd_spelling(s) for s in SPELLINGS[1:10]))

    def test_a_name_that_resolves_inside_is_refused(self):
        go = lambda host, ips: check(host, block=['169.254.169.254'], allow=['covers.example'], resolved=ips)
        self.assertEqual(go('covers.example', ['93.184.215.14']), 'connect to 93.184.215.14')
        self.assertEqual(go('covers.example', ['93.184.215.14', '::ffff:169.254.169.254']), 'refused: resolves to ::ffff:169.254.169.254')
        self.assertEqual(go('covers.example', ['10.0.0.8']), 'refused: resolves to 10.0.0.8')


if __name__ == '__main__':
    unittest.main()
