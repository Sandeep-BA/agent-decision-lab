"""Author: Sandeep Belgavi. Expected outcomes: a mixed check-and-reserve tool versus a query plus a keyed command."""
import json
import unittest
from pathlib import Path

import example

HERE = Path(__file__).parent
SC = example.scenarios()


class QueryCommandTools(unittest.TestCase):
    def test_expected_file_matches(self):
        expected = json.loads((HERE / "expected.json").read_text(encoding="utf-8"))
        for name, steps in SC.items():
            for design in ("mixed", "split"):
                self.assertEqual(example.run(design, steps), expected[name][design], (name, design))

    def test_split_design_reserves_once_per_request(self):
        for name, steps in SC.items():
            r = example.run("split", steps)
            requests = {rid for kind, rid, _ in steps if kind in ("decide", "retry", "duplicate")}
            self.assertEqual(r["copies_reserved"], len(requests), name)

    def test_mixed_tool_reserves_on_retries_duplicates_and_planning(self):
        got = {n: example.run("mixed", SC[n])["copies_reserved"] for n in SC}
        self.assertEqual(got, {"single_call": 1, "timeout_then_retry": 2, "duplicate_parallel_call": 2,
                               "checks_while_planning": 3, "busy_turn_then_next_customer": 3, "host_cache_on_reads": 2})

    def test_next_customer_is_starved_only_by_the_mixed_tool(self):
        self.assertEqual(example.run("mixed", SC["busy_turn_then_next_customer"])["reserved_per_customer"], {"Geetha": 3})
        self.assertEqual(example.run("split", SC["busy_turn_then_next_customer"])["reserved_per_customer"], {"Geetha": 1, "Jenya": 1})


if __name__ == "__main__":
    unittest.main()
