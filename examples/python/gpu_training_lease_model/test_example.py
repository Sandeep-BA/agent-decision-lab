"""Tests for the GPU lease admission model. Author: Sandeep Belgavi. Standard library only."""
import json
import unittest
from pathlib import Path

import model

HERE = Path(__file__).resolve().parent


def run(**over):
    p = dict(model.BASE)
    p.update(over)
    return model.run(p)


class Outcomes(unittest.TestCase):
    def test_generator_is_mulberry32(self):
        r = model.rng(1)
        self.assertEqual([r(), r(), r()], [0.6270739405881613, 0.002735721180215478, 0.5274470399599522])

    def test_training_lock_refuses_at_once_and_never_interrupts(self):
        m = run()['metrics']
        self.assertEqual((m['refused_at_once'], m['total_client_wait_s'], m['training_interruptions'], m['training_finished_at_min']), (38, 0, 0, 120.0))

    def test_pinned_makes_clients_wait_then_time_out(self):
        m = run(protection='pinned')['metrics']
        self.assertEqual((m['timed_out_after_waiting'], m['total_client_wait_s'], m['failed']), (35, 2100, 38))

    def test_no_protection_loses_training_work(self):
        m = run(protection='none')['metrics']
        self.assertEqual((m['training_interruptions'], m['training_work_lost_min'], m['training_finished_at_min']), (19, 69.0, 266.7))
        self.assertLess(run(protection='none', checkpoint_minutes=5)['metrics']['training_work_lost_min'], 69.0)

    def test_restart_rules(self):
        self.assertEqual(run()['metrics']['collisions_during_restart'], 0)
        self.assertEqual(run(restart_rule='fixed_15s')['metrics']['collisions_during_restart'], 1)
        self.assertEqual(run(restart_rule='no_grace')['metrics']['collisions_during_restart'], 3)
        self.assertEqual(run(restart_rule='fixed_15s', reattach_s=10)['metrics']['collisions_during_restart'], 0, 'a fast re-attach fits inside 15 seconds')
        self.assertEqual(run(restart_minute=-1, restart_rule='no_grace')['metrics']['collisions_during_restart'], 0)

    def test_second_card_turns_refusals_into_service(self):
        m = run(second_card='yes')['metrics']
        self.assertEqual((m['served_on_second_card'], m['failed']), (38, 0))

    def test_conservation(self):
        for name in model.PRESETS:
            m = model.run_preset(name)['metrics']
            self.assertEqual(m['requests'], m['served_on_this_card'] + m['served_on_second_card'] + m['failed'] + m['collisions_during_restart'], name)

    def test_rejects_bad_inputs(self):
        for over in ({'training_minutes': 9}, {'requests': 201}, {'protection': 'preempt'}, {'restart_rule': 'later'}, {'second_card': True},
                     {'restart_minute': 120}, {'seed': -1}, {'reattach_s': 1.5}):
            with self.assertRaises(ValueError):
                run(**over)

    def test_example_output_is_pinned(self):
        import example
        self.assertEqual(example.build(), json.loads((HERE / 'expected.json').read_text(encoding='utf-8')))


if __name__ == '__main__':
    unittest.main()
