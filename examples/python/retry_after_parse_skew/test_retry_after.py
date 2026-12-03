"""Tests for retry_after.py. Author: Sandeep Belgavi. Fixed clocks; no network."""
import random, unittest
from datetime import datetime, timedelta, timezone
from retry_after import parse_http_date, retry_after_seconds, next_wait

SERVER_NOW = datetime(2026, 11, 28, 10, 0, 0, tzinfo=timezone.utc)
FMT = '%a, %d %b %Y %H:%M:%S GMT'


def http(d):
    return d.strftime(FMT)


class RetryAfter(unittest.TestCase):
    def test_seconds_form(self):
        self.assertEqual(retry_after_seconds('120', SERVER_NOW), 120.0)
        self.assertEqual(retry_after_seconds(' 120 ', SERVER_NOW), 120.0)
        self.assertEqual(retry_after_seconds('0', SERVER_NOW), 0.0)

    def test_values_outside_the_grammar_are_unusable(self):
        for bad in ['1.5', '-5', '', 'tomorrow', '120, 60', '0x10']:
            self.assertIsNone(retry_after_seconds(bad, SERVER_NOW), bad)

    def test_cap(self):
        self.assertEqual(retry_after_seconds('99999999', SERVER_NOW, cap=300), 300.0)

    def test_three_date_formats(self):
        expected = datetime(1994, 11, 6, 8, 49, 37, tzinfo=timezone.utc)
        for text in ['Sun, 06 Nov 1994 08:49:37 GMT', 'Sunday, 06-Nov-94 08:49:37 GMT', 'Sun Nov  6 08:49:37 1994']:
            self.assertEqual(parse_http_date(text, SERVER_NOW), expected, text)

    def test_two_digit_year_more_than_50_years_ahead_is_past(self):
        self.assertEqual(parse_http_date('Friday, 01-Jan-99 00:00:00 GMT', SERVER_NOW).year, 1999)

    def test_date_in_the_past_means_now(self):
        self.assertEqual(retry_after_seconds(http(SERVER_NOW - timedelta(seconds=90)), SERVER_NOW), 0.0)

    def test_clock_skew_without_and_with_server_date(self):
        retry_at = http(SERVER_NOW + timedelta(seconds=90))
        fast_client = SERVER_NOW + timedelta(seconds=60)      # client clock 60 s ahead of the server
        slow_client = SERVER_NOW - timedelta(seconds=600)     # client clock 10 minutes behind
        self.assertEqual(retry_after_seconds(retry_at, fast_client), 30.0)
        self.assertEqual(retry_after_seconds(retry_at, slow_client), 300.0)   # 690 s, capped
        self.assertEqual(retry_after_seconds(retry_at, fast_client, server_date=http(SERVER_NOW)), 90.0)
        self.assertEqual(retry_after_seconds(retry_at, slow_client, server_date=http(SERVER_NOW)), 90.0)

    def test_next_wait_falls_back_to_backoff(self):
        rng = random.Random(28)
        wait, why = next_wait('soon', SERVER_NOW, attempt=3, rng=rng)
        self.assertEqual(why, 'backoff')
        self.assertTrue(0 <= wait <= 4.0)
        wait, why = next_wait('20', SERVER_NOW, attempt=3, rng=rng)
        self.assertEqual(why, 'retry-after')
        self.assertTrue(20 <= wait <= 22)

    def test_jitter_never_shortens_the_hint_or_passes_the_cap(self):
        rng = random.Random(1)
        for value in ('299', '300', '86400', '20'):
            hint = retry_after_seconds(value, SERVER_NOW, cap=300.0)
            for _ in range(200):
                wait, _why = next_wait(value, SERVER_NOW, attempt=1, rng=rng, cap=300.0)
                self.assertTrue(hint <= wait <= 300.0, (value, wait))

    def test_demo_matches_expected(self):
        import json
        from pathlib import Path
        from demo import table
        expected = json.loads((Path(__file__).resolve().parent / 'expected.json').read_text(encoding='utf-8'))
        self.assertEqual(table(), expected)


if __name__ == '__main__':
    unittest.main()
