"""Tests for the cron day-field example. Author: Sandeep Belgavi.
The croniter cross-check runs only when croniter is installed (requirements.txt pins 7.0.0)."""
import unittest
from datetime import date, datetime
import example as E

DEC = (2026, 12)


class DayFields(unittest.TestCase):
    def test_first_monday_attempt_fires_ten_times(self):
        days = E.days_in_month('0 9 1-7 * MON', *DEC, 'robfig')
        self.assertEqual(len(days), 10)                  # 1-7 plus the 14th, 21st and 28th
        self.assertEqual(E.days_in_month('0 9 1-7 * MON', *DEC, 'cronie'), days)

    def test_star_step_differs_between_rules(self):
        self.assertEqual(len(E.days_in_month('0 9 */2 * MON', *DEC, 'cronie')), 2)    # odd days that are Mondays
        self.assertEqual(len(E.days_in_month('0 9 */2 * MON', *DEC, 'robfig')), 18)   # odd days or Mondays
        self.assertEqual(len(E.days_in_month('0 9 1-31/2 * MON', *DEC, 'cronie')), 18)

    def test_posix_example_from_cronie_man_page(self):
        days = [x[-2:] for x in E.days_in_month('30 4 1,15 * 5', *DEC, 'cronie')]
        self.assertEqual(days, ['01', '04', '11', '15', '18', '25'])

    def test_guard_selects_exactly_first_monday(self):
        hits = [d for d in range(1, 32) if E.first_weekday_guard(date(2026, 12, d))]
        self.assertEqual(hits, [7])

    def test_sunday_as_zero_or_seven_in_cronie(self):  # cronie: 0 or 7 is Sunday; robfig v3 accepts 0-6 only
        self.assertEqual(E.days_in_month('0 9 * * 0', *DEC, 'cronie'), E.days_in_month('0 9 * * 7', *DEC, 'cronie'))

    def test_bad_field_rejected(self):
        with self.assertRaises(ValueError):
            E.parse_field('0-40', 1, 31)

    def test_matches_croniter_when_installed(self):
        try:
            from croniter import croniter
        except ImportError:
            self.skipTest('croniter not installed')
        for expr in E.FIXTURES:
            it, got = croniter(expr, datetime(2026, 11, 30, 23, 0)), []
            while True:
                t = it.get_next(datetime)
                if t.month != 12:
                    break
                got.append(t.date().isoformat())
            self.assertEqual(got, E.days_in_month(expr, *DEC, 'robfig'), expr)


if __name__ == '__main__':
    unittest.main()
