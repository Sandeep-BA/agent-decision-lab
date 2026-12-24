"""Tests for flag_migration.py and the recorded cosign runs. Author: Sandeep Belgavi. Run: python -m unittest -v"""
import json
import unittest
from pathlib import Path

from flag_migration import migrate

HERE = Path(__file__).resolve().parent
V317 = json.loads((HERE / 'measured_cosign_3_1_7.json').read_text())['runs']
V316 = json.loads((HERE / 'measured_cosign_3_1_6.json').read_text())['runs']


class Migration(unittest.TestCase):
    def test_tlog(self):
        self.assertEqual(migrate(['--insecure-ignore-tlog=true'])[0], ['--rekor-threshold=0'])
        self.assertEqual(migrate(['--insecure-ignore-tlog'])[0], ['--rekor-threshold=0'])
        self.assertEqual(migrate(['--insecure-ignore-tlog=false'])[0], [])

    def test_timestamps_warn(self):
        new, notes = migrate(['--use-signed-timestamps=true'])
        self.assertEqual(new, ['--timestamp-threshold=1'])
        self.assertTrue(any(n.startswith('CHECK') and 'stricter' in n for n in notes))
        self.assertEqual(migrate(['--use-signed-timestamps=false'])[0], [])

    def test_other_args_kept_in_order(self):
        args = ['verify', 'img', '--certificate-identity', 'x', '--private-infrastructure=true']
        self.assertEqual(migrate(args)[0], ['verify', 'img', '--certificate-identity', 'x', '--rekor-threshold=0'])

    def test_thresholds_above_one_and_env(self):
        notes = migrate(['--rekor-threshold=2'], env={'COSIGN_USE_SIGNED_TIMESTAMPS': 'true'})[1]
        self.assertTrue(any('bundle format' in n for n in notes))
        self.assertTrue(any('COSIGN_USE_SIGNED_TIMESTAMPS' in n for n in notes))
        self.assertTrue(any('3.1.7' in n for n in notes))


class RecordedRuns(unittest.TestCase):
    """The behaviour the warnings rely on, as recorded with the release binaries."""

    def test_old_flag_passes_new_flag_fails_for_a_signature_without_timestamp(self):
        self.assertEqual(V317['--use-signed-timestamps=true']['rc'], 0)
        self.assertEqual(V317['--timestamp-threshold=1']['rc'], 12)
        self.assertTrue(any('threshold not met: 0 < 1' in m for m in V317['--timestamp-threshold=1']['messages']))

    def test_deprecation_messages_name_the_replacement(self):
        self.assertTrue(any('replace --use-signed-timestamps=true with --timestamp-threshold=1' in m
                            for m in V317['--use-signed-timestamps=true']['messages']))
        self.assertTrue(any('replace --insecure-ignore-tlog=true with --rekor-threshold=0' in m
                            for m in V317['--insecure-ignore-tlog=true']['messages']))

    def test_rekor_threshold_zero_equals_ignore_tlog(self):
        self.assertEqual(V317['--rekor-threshold=0']['rc'], V317['--insecure-ignore-tlog=true']['rc'])
        self.assertTrue(any('expired certificate' in m for m in V317['--rekor-threshold=0']['messages']))
        self.assertTrue(any('unsupported' in m for m in V317['--rekor-threshold=2']['messages']))

    def test_default_unchanged_and_3_1_6_rejects_new_flags(self):
        self.assertEqual((V317['default']['rc'], V316['default']['rc']), (0, 0))
        self.assertEqual(V316['--timestamp-threshold=1']['rc'], 1)
        self.assertTrue(any('unknown flag' in m for m in V316['--rekor-threshold=0']['messages']))


if __name__ == '__main__':
    unittest.main()
