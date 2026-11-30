"""Tests for the microVM host audit. Author: Sandeep Belgavi."""
import copy, json, unittest
from pathlib import Path
import example as X

F = Path(__file__).resolve().parent / 'fixtures'
LAB = json.loads((F / 'lab-host-no-jailer.json').read_text(encoding='utf-8'))
JAILED = json.loads((F / 'jailed-host.json').read_text(encoding='utf-8'))


def details(r, sev):
    return [x['detail'] for x in r['findings'] if x['severity'] == sev]


class AuditTest(unittest.TestCase):
    def test_lab_setup_is_critical_on_every_axis(self):
        r = X.audit(LAB)
        self.assertEqual(r['worst'], 'critical')
        c = details(r, 'critical')
        self.assertTrue(any('not started by the jailer' in d for d in c))
        self.assertTrue(any('runs as root' in d for d in c))
        self.assertTrue(any('a version number alone is not proof' in d for d in c))
        self.assertEqual(len(details(r, 'high')), 4)  # no chroot, two env secrets, one key file

    def test_jailed_host_is_clean(self):
        r = X.audit(JAILED)
        self.assertEqual(r['worst'], 'ok')
        self.assertEqual(len(r['findings']), 1)

    def test_vendor_advisory_counts_as_evidence(self):
        h = copy.deepcopy(LAB); h['kernel']['vendor_advisory_fixed'] = 'distro advisory for CVE-2026-99999'
        self.assertFalse(any(x['scope'] == 'kernel' and x['severity'] == 'critical' for x in X.audit(h)['findings']))

    def test_shared_uid_and_disabled_seccomp_are_reported(self):
        h = copy.deepcopy(JAILED)
        h['firecracker_processes'][1]['uid'] = 64102
        h['firecracker_processes'][0]['args'].append('--no-seccomp')
        r = X.audit(h)
        self.assertTrue(any('seccomp disabled' in d for d in details(r, 'critical')))
        self.assertTrue(any('share uid' in d for d in details(r, 'warning')))


if __name__ == '__main__':
    unittest.main()
