"""Tests for the relative-date companion. Author: Sandeep Belgavi."""
import unittest
from datetime import date, datetime, timedelta, timezone

import dates as d

SAID = datetime(2026, 12, 23, 20, 30, tzinfo=timezone.utc)
ZONE = "Asia/Kolkata"


def span(phrase, on):
    r = d.resolve(phrase, on)
    return r.start, r.end


class DatesTest(unittest.TestCase):
    def test_day_comes_from_the_speaker_zone(self):
        self.assertEqual(d.local_day(SAID, ZONE), date(2026, 12, 24))
        self.assertEqual(d.write_memory("It came yesterday", SAID, ZONE)["dates"][0]["start"], "2026-12-23")

    def test_reading_the_phrase_later_moves_it(self):
        self.assertEqual(d.naive_read("It came yesterday", date(2027, 1, 6))[0].start, date(2027, 1, 5))

    def test_ambiguous_next_weekday_asks(self):
        m = d.write_memory("I will send it next Friday", SAID, ZONE)
        self.assertTrue(m["needs_question"])
        self.assertIn("2026-12-25 or 2027-01-01", m["dates"][0]["note"])

    def test_weeks_and_months(self):
        on = date(2026, 12, 24)
        self.assertEqual(span("last week", on), (date(2026, 12, 14), date(2026, 12, 20)))
        self.assertEqual(span("last month", on), (date(2026, 11, 1), date(2026, 11, 30)))
        self.assertEqual(span("next month", on), (date(2027, 1, 1), date(2027, 1, 31)))
        self.assertEqual(span("last month", date(2027, 3, 31)), (date(2027, 2, 1), date(2027, 2, 28)))

    def test_every_day_of_two_years_keeps_simple_invariants(self):
        for i in range(731):
            on = date(2027, 1, 1) + timedelta(days=i)
            self.assertEqual(d.resolve("3 days ago", on).start, on - timedelta(days=3))
            back = d.resolve("last friday", on).start
            self.assertEqual(back.weekday(), 4)
            self.assertTrue(1 <= (on - back).days <= 7)
            nxt = d.resolve("next friday", on)
            self.assertTrue(nxt.start is None or nxt.start > on)

    def test_text_without_a_phrase_has_no_dates(self):
        m = d.write_memory("The customer prefers paperback", SAID, ZONE)
        self.assertEqual((m["dates"], m["needs_question"]), ([], False))


if __name__ == "__main__":
    unittest.main()
