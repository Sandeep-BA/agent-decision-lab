"""Tests for the CronJob start-decision model. Author: Sandeep Belgavi."""
import json
import unittest
from pathlib import Path
import model as M


def m(name, **over):
    return M.run_preset(name, **over)['metrics']


class CronJobModelTest(unittest.TestCase):
    def test_downtime_starts_only_the_most_recent_missed_time(self):
        r = m('controller_down_no_deadline')
        self.assertEqual((r['started'], r['neverStarted'], r['tooManyMissedWarnings']), (38, 112, 1))
        rows = [x for x in M.run_preset('controller_down_no_deadline')['rows'] if x['at'] == '02:22:00']
        self.assertEqual([x['event'] for x in rows], ['TooManyMissedTimes', 'SuccessfulCreate'])
        self.assertEqual(rows[1]['scheduled'], '02:22:00')

    def test_deadline_limits_the_count_not_the_outcome(self):
        a, b = m('controller_down_no_deadline'), m('controller_down_deadline_200')
        self.assertEqual(b['tooManyMissedWarnings'], 0)
        self.assertEqual((a['started'], a['neverStarted']), (b['started'], b['neverStarted']))

    def test_under_100_missed_is_silent_and_still_runs_once(self):
        r = m('hourly_down_two_days')
        self.assertEqual((r['neverStarted'], r['tooManyMissedWarnings']), (48, 0))

    def test_forbid_starts_late_after_the_previous_job_without_a_deadline(self):
        r = m('forbid_long_job')
        self.assertEqual((r['started'], r['startedLate'], r['forbidSkips']), (3, 2, 7))
        self.assertEqual(m('forbid_with_deadline')['startedLate'], 0)

    def test_replace_can_starve_a_job_longer_than_the_interval(self):
        r = m('replace_long_job')
        self.assertEqual((r['replacedJobs'], r['completed']), (7, 0))
        self.assertEqual(m('allow_overlap')['maxConcurrent'], 3)

    def test_deadline_shorter_than_controller_lag_never_starts_and_emits_nothing(self):
        r = M.run_preset('deadline_below_lag')
        self.assertEqual((r['metrics']['started'], r['metrics']['missScheduleEvents'], len(r['rows'])), (0, 0, 0))
        self.assertEqual(m('deadline_below_lag', deadline=20)['started'], 5)

    def test_resume_after_suspension_behaves_like_downtime(self):
        self.assertEqual(m('suspended_then_resumed')['tooManyMissedWarnings'], 1)

    def test_validation(self):
        for bad in ('down 5', 'down 9 3', 'sleep 1 2', 'down x 3'):
            with self.assertRaises(ValueError):
                M.run_preset('forbid_long_job', events=bad)
        with self.assertRaises(ValueError):
            M.run_preset('forbid_long_job', policy='Sometimes')
        with self.assertRaises(ValueError):
            M.run_preset('forbid_long_job', interval=0)

    def test_expected_file_matches(self):
        exp = json.loads(Path(__file__).with_name('expected.json').read_text(encoding='utf-8'))
        self.assertEqual(exp, {k: M.run_preset(k)['metrics'] for k in M.PRESETS})


if __name__ == '__main__':
    unittest.main()
