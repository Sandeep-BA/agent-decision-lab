"""Tests for the deadline tool. Author: Sandeep Belgavi."""
import json, subprocess, sys, unittest
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
from deadline import STORE, return_deadline, check_reply, naive_business_days_utc

HERE = Path(__file__).resolve().parent
utc = lambda s: datetime.fromisoformat(s).replace(tzinfo=timezone.utc)


class DeadlineTests(unittest.TestCase):
    def test_example_output_matches_expected(self):
        out = subprocess.run([sys.executable, 'example.py'], cwd=HERE, capture_output=True, text=True, check=True).stdout
        self.assertEqual(json.loads(out), json.loads((HERE / 'expected.json').read_text(encoding='utf-8')))

    def test_cutoff_is_judged_in_store_time(self):
        # 17:30 UTC is 18:30 in London during summer time: after the cut-off.
        r = return_deadline(utc('2026-06-05T17:30:00'))
        self.assertEqual(r['effective_delivery_date'], '2026-06-08')
        self.assertEqual(r['deadline_store_time'][:10], '2026-06-22')
        self.assertEqual(naive_business_days_utc(utc('2026-06-05T17:30:00')), '2026-06-19')

    def test_holidays_are_skipped(self):
        r = return_deadline(utc('2026-12-18T10:00:00'))
        self.assertNotIn('2026-12-25', r['counted_business_days'])
        self.assertNotIn('2026-12-28', r['counted_business_days'])
        self.assertNotIn('2027-01-01', r['counted_business_days'])
        self.assertEqual(len(r['counted_business_days']), 10)

    def test_weekend_delivery_counts_from_the_next_business_day(self):
        r = return_deadline(utc('2026-10-24T09:00:00'))  # Saturday
        self.assertEqual(r['effective_delivery_date'], '2026-10-26')
        self.assertEqual(r['counted_business_days'][0], '2026-10-27')

    def test_deadline_end_crosses_the_summer_time_change(self):
        r = return_deadline(utc('2026-10-23T09:00:00'))
        self.assertTrue(r['deadline_store_time'].endswith('+00:00'))
        self.assertEqual(r['deadline_utc'], '2026-11-06T23:59:59Z')

    def test_customer_time_zone_can_change_the_calendar_date(self):
        r = return_deadline(utc('2026-10-23T09:00:00'), customer_tz='Asia/Kolkata')
        self.assertTrue(r['customer_text'].startswith('Saturday 07 November 2026'))

    def test_calendar_version_changes_with_any_holiday(self):
        other = replace(STORE, holidays=STORE.holidays + ('2026-11-06',))
        self.assertNotEqual(other.version, STORE.version)
        self.assertEqual(return_deadline(utc('2026-10-23T09:00:00'), calendar=other)['deadline_store_time'][:10], '2026-11-09')

    def test_naive_datetimes_are_rejected(self):
        with self.assertRaises(ValueError):
            return_deadline(datetime(2026, 10, 23, 9, 0))

    def test_reply_guard(self):
        r = return_deadline(utc('2026-10-23T09:00:00'))
        self.assertEqual(check_reply('Until ' + r['customer_text'] + '.', r), (True, 'ok'))
        self.assertFalse(check_reply('Until ' + r['customer_text'] + ', or 2026-11-09 at the latest.', r)[0])
        self.assertFalse(check_reply('You have ten business days.', r)[0])


if __name__ == '__main__':
    unittest.main()
