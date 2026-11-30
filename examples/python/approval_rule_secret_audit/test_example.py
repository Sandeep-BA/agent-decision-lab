"""Tests for the approval-rule credential audit. Fixture values are synthetic. Author: Sandeep Belgavi."""
import json
import subprocess
import sys
import unittest
from pathlib import Path
import audit as A


class AuditTest(unittest.TestCase):
    def test_each_detector_finds_its_form(self):
        cases = {
            'env assignment': 'MYSQL_PWD=not-a-real-pw mysql shop',
            'sshpass -p': 'sshpass -p "not-a-real-pw" ssh host',
            'mysql -p': 'mysqldump -u r -pnot-a-real-pw shop',
            '--password=': 'tool --password=not-a-real-pw',
            'curl -u': 'curl -s -u svc:not-a-real-pw https://h/x',
            'URL userinfo': 'redis-cli -u redis://app:not-a-real-pw@cache:6379',
            'Authorization header': "curl -H 'Authorization: Bearer not-a-real-token' https://h",
        }
        for det, cmd in cases.items():
            self.assertIn(det, [d for d, _ in A.scan_command(cmd)], cmd)

    def test_references_are_not_values(self):
        for cmd in ('PGPASSWORD=$PGPASSWORD psql', 'PGPASSWORD="${PGPASSWORD}" psql', 'sshpass -p $SSHPASS ssh h', 'curl -u svc:$TOKEN https://h', 'set API_TOKEN=%API_TOKEN%'):
            self.assertEqual(A.scan_command(cmd), [], cmd)

    def test_values_are_fingerprinted_not_printed(self):
        [(det, fp)] = A.scan_command('PGPASSWORD=not-a-real-1 psql')
        self.assertNotIn('not-a-real-1', fp)
        self.assertTrue(fp.startswith('sha256:') and fp.endswith('(12 chars)'))

    def test_a_format_only_scanner_misses_every_fixture_secret(self):
        text = Path(__file__).with_name('fixtures').joinpath('.claude', 'settings.local.json').read_text(encoding='utf-8')
        found = A.scan_settings_text(text, 'fixture')
        self.assertEqual(len(found), 6)
        self.assertFalse(any(f['format_only_scanner_flags_it'] for f in found))

    def test_only_bash_and_powershell_rules_are_read(self):
        s = json.dumps({'permissions': {'allow': ['Read(./secrets/**)', 'WebFetch(domain:example.com)', 'Bash(PGPASSWORD=not-a-real-pw psql)']}})
        self.assertEqual(len(A.scan_settings_text(s, 'x')), 1)
        self.assertEqual(A.scan_settings_text('{not json', 'x')[0]['detector'], 'unparseable settings file')

    def test_history_keeps_what_the_current_tree_dropped(self):
        out = subprocess.run([sys.executable, 'example.py'], capture_output=True, text=True, cwd=Path(__file__).parent, check=True).stdout
        got = json.loads(out)
        self.assertEqual(got['history'], {'findings_in_history': 6, 'still_in_current_tree': 0})
        self.assertEqual(got, json.loads(Path(__file__).with_name('expected.json').read_text(encoding='utf-8')))


if __name__ == '__main__':
    unittest.main()
