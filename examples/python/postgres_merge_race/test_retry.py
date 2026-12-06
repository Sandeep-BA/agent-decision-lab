"""Offline tests for the retry wrapper. Author: Sandeep Belgavi."""
import contextlib, unittest
from retry import MERGE_SQL, UniqueViolation, add_stock


class FakeConn:
    def __init__(self, failures):
        self.failures, self.calls = failures, 0

    @contextlib.contextmanager
    def transaction(self):
        yield

    def execute(self, sql, params):
        self.calls += 1
        if self.calls <= self.failures:
            raise UniqueViolation()


class RetryTests(unittest.TestCase):
    def test_second_attempt_succeeds(self):
        c = FakeConn(1)
        self.assertEqual(add_stock(c, "978-0-0000-0001-1", 2), 2)

    def test_gives_up(self):
        with self.assertRaises(UniqueViolation):
            add_stock(FakeConn(5), "978-0-0000-0001-1", 2, attempts=3)

    def test_sql_has_both_branches(self):
        self.assertIn("WHEN MATCHED", MERGE_SQL)
        self.assertIn("WHEN NOT MATCHED", MERGE_SQL)


if __name__ == "__main__":
    unittest.main()
