"""Author: Sandeep Belgavi."""
import os
import unittest

import totals as t


class TotalsTest(unittest.TestCase):
    def setUp(self):
        self.r = t.sqlite()

    def test_two_joins_multiply_each_total_by_the_other_count(self):
        self.assertEqual(self.r['two joins'][0], (1, 2500 * 2, 2500 * 3))

    def test_two_joins_drop_the_unpaid_order(self):
        self.assertNotIn(3, [row[0] for row in self.r['two joins']])

    def test_distinct_loses_equal_amounts(self):
        self.assertEqual(self.r['sum(distinct)'][0], (1, 2500, 1250))
        self.assertEqual(self.r['sum(distinct)'][1], (2, 900, 1800))

    def test_two_repairs_match_the_truth(self):
        self.assertEqual(self.r['aggregate first'], t.truth())
        self.assertEqual(self.r['union all'], t.truth())

    def test_check_names_exactly_the_orders_with_a_wrong_total(self):
        self.assertEqual(self.r['fan-out check'], [(1, 6, 3, 2), (2, 2, 2, 1), (4, 2, 1, 2)])
        wrong = [a[0] for a, b in zip(self.r['left joins'], t.truth()) if (a[1], a[2] or 0) != b[1:]]
        self.assertEqual([row[0] for row in self.r['fan-out check']], wrong)

    @unittest.skipUnless(os.environ.get('DATABASE_URL'), 'DATABASE_URL is not set')
    def test_postgres_agrees(self):
        p = t.postgres(os.environ['DATABASE_URL'])
        self.assertTrue(any('rows=1000000' in line for line in p.pop('plan')))
        self.assertEqual(p, self.r)


if __name__ == '__main__':
    unittest.main()
