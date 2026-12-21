"""Expected outcomes for check-out leases and takeover. Author: Sandeep Belgavi. Run: python -m unittest -v"""
import random
import unittest

import checkout as c


class Checkout(unittest.TestCase):
    def test_scenario_table(self):
        want = {
            "person takes over during the model call": {"start_check": True, "lease": False, "fenced": False},
            "agent paused past its lease, second instance took the case": {"start_check": True, "lease": True, "fenced": False},
            "agent finishes before the person arrives": {"start_check": False, "lease": False, "fenced": False},
        }
        for title, row in want.items():
            for pol, bad in row.items():
                self.assertEqual(c.simulate(policy=pol, **c.SCENARIOS[title])["bad"], bad, (title, pol))

    def test_person_edit_survives_under_fencing(self):
        r = c.simulate()
        self.assertEqual([(w["actor"], w["accepted"]) for w in r["writes"]], [("person", True), ("agent1", False)])
        self.assertIn("holder is now Geetha", r["trace"][-1]["detail"])
        self.assertEqual(r["final_epoch"], 2)

    def test_stale_epoch_is_the_only_difference(self):
        o = c.SCENARIOS["agent paused past its lease, second instance took the case"]
        lease, fenced = c.simulate(policy="lease", **o), c.simulate(policy="fenced", **o)
        self.assertEqual(lease["stale_accepted"], 1)
        self.assertIn("epoch 1 is stale, current 2", [e["detail"] for e in fenced["trace"] if e["action"] == "write"][0])

    def test_renewal_keeps_a_long_call(self):
        self.assertEqual(c.simulate(person_at=-1, lease=4, renew=False)["accepted"], 0)
        self.assertEqual(c.simulate(person_at=-1, lease=4)["accepted"], 1)

    def test_store_agrees_with_simulation(self):
        rnd = random.Random(21)
        for _ in range(2000):
            o = dict(lease=rnd.randint(1, 15), model=rnd.randint(1, 15), pause=rnd.randint(0, 20),
                     person_at=rnd.choice([-1] + list(range(0, 25))), person_idle=rnd.randint(1, 30),
                     agent2_at=rnd.choice([-1] + list(range(0, 30))), renew=rnd.random() < 0.5)
            sim = [w["accepted"] for w in c.simulate(policy="fenced", **o)["writes"]]
            store, _ = c.run_store(**o)
            self.assertEqual(sim, store, o)
            self.assertFalse(c.simulate(policy="fenced", **o)["bad"], o)

    def test_invalid_input(self):
        for o in ({"lease": 0}, {"model": 1.5}, {"person_at": -2}, {"policy": "random"}, {"renew": "yes"}, {"agent2_at": 241}):
            with self.assertRaises(ValueError):
                c.simulate(**o)


if __name__ == "__main__":
    unittest.main()
