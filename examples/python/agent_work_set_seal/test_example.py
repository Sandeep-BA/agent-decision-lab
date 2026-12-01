"""Expected outcomes for the work set completion model and the WorkSet runtime. Author: Sandeep Belgavi."""
import json
import threading
import unittest

import example
import model
from workset import SealedError, WorkSet


class ModelTest(unittest.TestCase):
    def test_matches_expected_json(self):
        with open('expected.json', encoding='utf-8') as f:
            self.assertEqual(example.build(), json.load(f))

    def test_empty_queue_declares_between_planner_rounds(self):
        m = model.run_preset('empty_queue_slow_planner')['metrics']
        self.assertEqual((m['verdict'], m['declared_complete_ms'], m['true_done_ms'], m['items_after_declaration']), ('premature', 652, 5261, 9))

    def test_quiet_period_trades_correctness_for_delay(self):
        self.assertEqual(model.run_preset('quiet_period_short')['metrics']['verdict'], 'premature')
        m = model.run_preset('quiet_period_long')['metrics']
        self.assertEqual((m['items_after_declaration'], m['wait_after_last_item_ms']), (0, 2000))

    def test_seal_is_exact(self):
        for name in ('sealed_barrier', 'sealed_children_before_finish', 'sealed_late_admission'):
            m = model.run_preset(name)['metrics']
            self.assertEqual((m['items_after_declaration'], m['wait_after_last_item_ms']), (0, 0), name)
            self.assertEqual(m['declared_complete_ms'], m['true_done_ms'], name)
        self.assertEqual(model.run_preset('sealed_late_admission')['metrics']['refused_after_seal'], 1)

    def test_child_admitted_after_parent_done_breaks_the_seal(self):
        m = model.run_preset('sealed_children_after_finish')['metrics']
        self.assertEqual((m['verdict'], m['items_after_declaration']), ('premature', 3))

    def test_seal_holds_for_every_seed(self):
        for seed in range(200):
            for spawn in (0, 30, 80):
                m = model.run_preset('sealed_barrier', seed=seed, child_spawn_pct=spawn, planner_think_ms=seed * 7)['metrics']
                self.assertEqual(m['items_after_declaration'], 0, (seed, spawn))

    def test_invalid_inputs_rejected(self):
        for over in ({'rule': 'idle'}, {'planner_rounds': 0}, {'item_max_ms': 100, 'item_min_ms': 200}, {'seed': 1.5},
                     {'child_admit': 'later'}, {'late_after_ms': 20001}, {'quiet_ms': True}):
            with self.assertRaises(ValueError, msg=str(over)):
                model.run_preset('sealed_barrier', **over)

    def test_rng_matches_javascript_port(self):
        r = model.rng(1)
        self.assertEqual([r(), r(), r()], [0.6270739405881613, 0.002735721180215478, 0.5274470399599522])


class WorkSetTest(unittest.TestCase):
    def test_wait_needs_seal_and_zero(self):
        ws = WorkSet()
        ws.admit()
        ws.done()
        self.assertFalse(ws.wait(timeout=0.01))
        ws.seal()
        self.assertTrue(ws.wait(timeout=0.01))

    def test_planner_admission_after_seal_refused_children_allowed(self):
        ws = WorkSet()
        ws.admit()
        ws.seal()
        with self.assertRaises(SealedError):
            ws.admit()
        ws.admit(by_running_item=True)
        ws.done()
        self.assertFalse(ws.complete())
        ws.done()
        self.assertTrue(ws.complete())
        with self.assertRaises(SealedError):
            ws.admit(by_running_item=True)

    def test_threads(self):
        ws = WorkSet()
        finished = []

        def item(n):
            if n < 20:
                ws.admit(by_running_item=True)
                threading.Thread(target=item, args=(n + 10,)).start()
            finished.append(n)
            ws.done()

        for n in range(10):
            ws.admit()
            threading.Thread(target=item, args=(n,)).start()
        ws.seal()
        self.assertTrue(ws.wait(timeout=5))
        self.assertEqual(sorted(finished), list(range(30)))


if __name__ == '__main__':
    unittest.main()
