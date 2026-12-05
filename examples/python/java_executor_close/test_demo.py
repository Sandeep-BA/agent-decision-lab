"""Checks on recorded and, when possible, live probe output. Author: Sandeep Belgavi."""
import shutil, unittest
from pathlib import Path
from run_probe import check, parse, run_live


class ProbeTests(unittest.TestCase):
    def test_recorded_output(self):
        values = parse(Path(__file__).with_name("recorded-output.txt").read_text())
        self.assertEqual(values["java.version"], "23.0.2")
        self.assertEqual(check(values), [])

    @unittest.skipUnless(shutil.which("javac"), "javac not on PATH")
    def test_live_output(self):
        self.assertEqual(check(parse(run_live())), [])


if __name__ == "__main__":
    unittest.main()
