"""Tests: the segment model against the recorded pgjdbc probe output. Author: Sandeep Belgavi."""
import json
import re
import unittest
from pathlib import Path

import segments as s

HERE = Path(__file__).parent


def recorded_lines(name):
    return (HERE / "recorded" / name).read_text(encoding="utf-8").splitlines()


class Model(unittest.TestCase):
    def test_rewrite_chunks_match_server_log(self):
        self.assertEqual(s.rewrite_chunks(1000), [512, 256, 128, 64, 32, 8])
        self.assertEqual(sum(s.rewrite_chunks(20000)), 20000)

    def test_segments_are_255_statements(self):
        self.assertEqual([len(x) for x in s.segments(1000)], [255, 255, 255, 235])
        self.assertEqual(len(s.segments(255)), 1)
        self.assertEqual(len(s.segments(256)), 2)

    def test_matches_recorded_table(self):
        got = {}
        for line in recorded_lines("batch_result.txt")[1:]:
            m = re.match(r"rewrite=(\w+) (clean|dup at 500)(?: 1000 rows)? autocommit=(\w+):.*rowsAfter=(\d+)", line)
            rewrite, kind, autocommit, after = m.group(1) == "true", m.group(2), m.group(3) == "true", int(m.group(4))
            pred = s.predict(1000, None if kind == "clean" else 499, rewrite, autocommit)
            self.assertEqual(pred["rows_committed"], after, line)
            em = re.search(r"Batch entry (\d+)", line)
            if em:
                self.assertEqual(pred["error_names_entry"], int(em.group(1)), line)
            got[(rewrite, kind, autocommit)] = after
        self.assertEqual(len(got), 6)

    def test_predicts_other_failing_rows(self):
        for line in recorded_lines("prefix_check.txt")[1:]:
            m = re.match(r"dup at (\d+) .*okOrNoInfo=(\d+) EXECUTE_FAILED=(\d+).*rowsAfter=(\d+)", line)
            row, ok, failed, after = map(int, m.groups())
            pred = s.predict(1000, row - 1, rewrite=False, autocommit=True)
            self.assertEqual(pred["rows_committed"], after)
            self.assertEqual(pred["counts"], {"1": ok, "-3": failed})

    def test_autocommit_off_commits_nothing(self):
        for row in range(0, 1000, 37):
            for rewrite in (False, True):
                self.assertEqual(s.predict(1000, row, rewrite, False)["rows_committed"], 0)

    def test_expected_output(self):
        self.assertEqual(s.demo(), json.loads((HERE / "expected_output.json").read_text()))


if __name__ == "__main__":
    unittest.main()
