"""Author: Sandeep Belgavi"""
import unittest
import case_ids as c


class CaseIdTest(unittest.TestCase):
    def setUp(self):
        self.case = c.encode('case', 154_321_987)

    def test_round_trip_and_reading_rules(self):
        self.assertEqual(self.case, 'case_4K5H23Y')
        for text in (self.case, self.case.lower(), 'case_4K5-H23Y', ' case_4K5H23Y '):
            self.assertEqual(c.check(text, 'case', {self.case}, {self.case}), ('OK', self.case))
        one = c.encode('case', 33)
        self.assertEqual(c.check(one.replace('1', 'l').replace('0', 'O'), 'case', {one}, {one})[0], 'OK')

    def test_mod37_catches_every_error_in_four_classes(self):
        for name, (missed, total) in c.error_rates('mod37').items():
            self.assertEqual(missed, 0, name)
            self.assertGreater(total, 1000)

    def test_luhn_misses_some_swaps(self):
        r = c.error_rates('luhn32')
        self.assertEqual(r['substitution'][0], 0)
        self.assertGreater(r['adjacent_swap'][0], 0)
        self.assertEqual(*r['jump_swap'])

    def test_invented_ids_pass_about_one_time_in_37(self):
        self.assertAlmostEqual(c.invented_pass_rate('mod37'), 1 / 37, delta=0.002)

    def test_prefix_is_covered_by_the_check(self):
        order = c.encode('ord', 154_321_987)
        self.assertEqual(c.check(order, 'case')[0], 'WRONG_TYPE')
        self.assertEqual(c.check('case' + order[3:], 'case')[0], 'BAD_CHECK')

    def test_a_valid_id_still_needs_to_be_read_in_this_run(self):
        self.assertEqual(c.check(self.case, 'case', {self.case}, set())[0], 'NOT_IN_RUN')
        self.assertEqual(c.check(self.case, 'case', set(), {self.case})[0], 'NOT_FOUND')

    def test_malformed(self):
        for t in ('', '154321987', 'case_', 'case_4K5H23', 'case_4K5H2!Y', 'case_4K5H*3Y', 'book_4K5H23Y'):
            self.assertEqual(c.check(t, 'case')[0], 'MALFORMED', t)


if __name__ == '__main__':
    unittest.main()
