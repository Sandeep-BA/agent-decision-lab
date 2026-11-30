"""Tests for the SQLite lock model, including a comparison with real SQLite. Author: Sandeep Belgavi."""
import json, unittest
from pathlib import Path
import example as ex

HERE = Path(__file__).resolve().parent
EXPECTED = json.loads((HERE / 'expected.json').read_text(encoding='utf-8'))


class ModelTest(unittest.TestCase):
    def run_fixture(self, name):
        f = ex.load()[name]
        return ex.model(f['journal'], f['busy_ms'], ex.parse(f['timeline']))

    def test_expected_metrics(self):
        for name, want in EXPECTED.items():
            with self.subTest(name=name):
                self.assertEqual(self.run_fixture(name)['metrics'], want)

    def test_read_then_write_fails_without_waiting(self):
        rows = self.run_fixture('deferred-rollback')['rows']
        a_update = next(r for r in rows if r['conn'] == 'A' and r['stmt'] == 'UPDATE')
        self.assertEqual((a_update['result'], a_update['waited_ms']), ('SQLITE_BUSY', 0))

    def test_immediate_waits_instead(self):
        rows = self.run_fixture('immediate-rollback')['rows']
        b_begin = next(r for r in rows if r['conn'] == 'B' and r['stmt'] == 'BEGIN IMMEDIATE')
        self.assertEqual((b_begin['result'], b_begin['waited_ms']), ('OK', 500))

    def test_timeout_boundary(self):
        # Model tie rule: a lock released in the tick the timeout expires is still taken (A acts before B).
        tl = ex.parse('0 A BEGIN IMMEDIATE\n0 A UPDATE\n100 B UPDATE\n1101 A COMMIT')
        self.assertEqual(ex.model('rollback', 1000, tl)['metrics']['busy_errors'], 1)
        tl = ex.parse('0 A BEGIN IMMEDIATE\n0 A UPDATE\n100 B UPDATE\n1100 A COMMIT')
        self.assertEqual(ex.model('rollback', 1000, tl)['metrics']['busy_errors'], 0)

    def test_validation(self):
        for bad in ['', '0 C SELECT', 'x A SELECT', '0 A DELETE', '70000 A SELECT']:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                ex.parse(bad)
        with self.assertRaises(ValueError):
            ex.model('memory', 10, ex.parse('0 A SELECT'))


class RealSqliteTest(unittest.TestCase):
    def test_model_matches_real_sqlite(self):
        for name, f in ex.load().items():
            with self.subTest(name=name):
                tl = ex.parse(f['timeline'])
                m, r = ex.model(f['journal'], f['busy_ms'], tl), ex.real(f['journal'], f['busy_ms'], tl)
                self.assertEqual(ex.outcome(m['rows']), ex.outcome(r['rows']))
                self.assertEqual(m['final_qty'], r['final_qty'])


if __name__ == '__main__':
    unittest.main()
