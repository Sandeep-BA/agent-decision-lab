"""Checks for the timestamp and timestamptz probe. Author: Sandeep Belgavi.

The recorded tests read recorded-postgresql-18.4.json and need only the standard library.
With PG_DSN set to a scratch database, test_live reruns probe.py and requires the same results.
"""
import json
import os
import unittest


def load():
    with open('recorded-postgresql-18.4.json', encoding='utf-8') as f:
        return json.load(f)


class Recorded(unittest.TestCase):
    def setUp(self):
        self.r = load()

    def test_timestamptz_is_one_instant_rendered_per_session(self):
        reads = self.r['same_row_three_sessions']
        self.assertEqual({v['epoch_tstz'] for v in reads.values()}, {1795060800})
        self.assertEqual([reads[z]['tstz'] for z in ('Asia/Kolkata', 'Europe/London', 'America/New_York')],
                         ['2026-11-19 09:30:00+05:30', '2026-11-19 04:00:00+00', '2026-11-18 23:00:00-05'])

    def test_timestamp_keeps_digits_and_ignores_an_offset_in_the_literal(self):
        self.assertEqual({v['ts'] for v in self.r['same_row_three_sessions'].values()}, {'2026-11-19 09:30:00'})
        self.assertEqual(self.r['offset_literal_utc_session'], {'ts': '2026-11-19 09:30:00', 'tstz': '2026-11-19 04:00:00+00'})

    def test_casts_and_comparisons_depend_on_the_session_zone(self):
        self.assertEqual(self.r['cast_epoch_difference_hours'], 5.5)
        self.assertEqual(self.r['ts_equals_tstz_by_session'], {'Asia/Kolkata': True, 'UTC': False})

    def test_at_time_zone_and_posix_offsets(self):
        a = self.r['at_time_zone']
        self.assertEqual(a['timestamp_at_kolkata_gives_tstz'], '2026-11-19 04:00:00+00')
        self.assertEqual(a['tstz_at_kolkata_gives_timestamp'], '2026-11-19 09:30:00')
        self.assertEqual(a['posix_plus_0530_string'], '2026-11-18 22:30:00')
        self.assertEqual(a['interval_plus_0530'], '2026-11-19 09:30:00')

    def test_dst_gap_and_overlap(self):
        d = self.r['london_dst']
        self.assertEqual(d['spring_0130_missing'], '2026-03-29 01:30:00+00')
        self.assertEqual(d['autumn_0130_repeated'], d['autumn_second_0130_utc'])
        self.assertEqual(d['autumn_both_render_as'], ['2026-10-25 01:30:00', '2026-10-25 01:30:00'])
        self.assertEqual((d['day_length_hours_oct25'], d['plus_1_day'], d['plus_24_hours']), (25, '2026-10-25 12:00:00+00', '2026-10-25 11:00:00+00'))

    def test_days_depend_on_the_zone(self):
        o = self.r['orders_per_day']
        self.assertEqual(o['UTC'], {'2026-11-18': 2, '2026-11-19': 2})
        self.assertEqual(o['Asia/Kolkata'], o['explicit_kolkata_in_utc_session'])
        self.assertEqual(self.r['bytes'], {'ts': 8, 'tstz': 8})


@unittest.skipUnless(os.environ.get('PG_DSN'), 'set PG_DSN to a scratch database to rerun the probe')
class Live(unittest.TestCase):
    def test_live(self):
        import probe
        live = probe.main()
        rec = load()
        live.pop('server_version'); rec.pop('server_version')
        self.assertEqual(json.loads(json.dumps(live, default=str)), rec)


if __name__ == '__main__':
    unittest.main()
