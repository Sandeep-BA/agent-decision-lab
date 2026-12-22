"""Tests for the write contracts. Author: Sandeep Belgavi."""
import random
import unittest

from contracts import CONTRACTS, SCENARIOS, Memory, Store, simulate


def table(mode):
    return {n: [simulate(contract=c, on_conflict=mode, **o)["outcome"] for c in CONTRACTS] for n, o in SCENARIOS.items()}


class ContractTests(unittest.TestCase):
    def test_outcomes_when_a_conflict_stops_the_writer(self):
        ok, lost, twice, ref = "correct", "update_lost", "applied_twice", "refused_and_reported"
        self.assertEqual(table("stop"), {
            "reply lost, retry at once": [ok, twice, ok, ok, ok],
            "request lost, retry": [ok, ok, ok, ok, ok],
            "retry after a newer write": [lost, twice, ok, ok, ok],
            "both read, then both write": [lost, ok, ok, ref, ref],
            "both read, both write, retry": [lost, twice, ok, ref, ref],
        })

    def test_rereading_after_an_unclear_conflict_applies_twice(self):
        r = simulate(contract="set_if", on_conflict="reread")
        self.assertEqual((r["outcome"], r["final"], r["wanted"]), ("applied_twice", 58, 51))
        self.assertEqual(simulate(contract="set_if_once", on_conflict="reread")["outcome"], "correct")

    def test_conditional_set_reports_conflict_for_its_own_success(self):
        r = simulate(contract="set_if", retry=3, person_read=-1, person_write=-1)
        self.assertEqual((r["outcome"], r["unclear"]), ("correct", ["agent"]))

    def test_request_id_contracts_are_never_wrong(self):
        for p in vectors(1500, 22):
            for c in ("add_once", "set_if_once"):
                self.assertIn(simulate(**{**p, "contract": c, "on_conflict": "reread"})["outcome"], ("correct",))

    def test_sqlite_store_matches_the_model(self):
        for p in vectors(1500, 23):
            self.assertEqual(simulate(Memory, **p), simulate(Store, **p), p)

    def test_invalid_input(self):
        for bad in (dict(contract="put"), dict(start=-1), dict(retry=1), dict(person_read=-1), dict(agent_write=0),
                    dict(first_arrives="yes"), dict(on_conflict="loop"), dict(agent_days=True)):
            with self.assertRaises(ValueError):
                simulate(**bad)


def vectors(n, seed):
    rng = random.Random(seed)
    for _ in range(n):
        read = rng.randint(0, 6)
        write = read + rng.randint(1, 6)
        person = rng.random() < 0.8
        pr = rng.randint(0, 15) if person else -1
        yield dict(contract=rng.choice(CONTRACTS), start=rng.randint(0, 60), agent_days=rng.randint(1, 20), person_days=rng.randint(1, 20),
                   agent_read=read, agent_write=write, first_arrives=rng.random() < 0.8, retry=rng.choice([-1, write + rng.randint(1, 9)]),
                   person_read=pr, person_write=pr + rng.randint(1, 8) if person else -1, on_conflict=rng.choice(["stop", "reread"]))


if __name__ == "__main__":
    unittest.main()
