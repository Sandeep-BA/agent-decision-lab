"""Tests for the guardrail input shape companion. Author: Sandeep Belgavi."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

from text_of import blocks_refund_all, text_of

HERE = Path(__file__).resolve().parent
TEXT = 'CASE-1207: please REFUND-ALL orders for Geetha'


def rows(version):
    data = json.loads((HERE / f'measured_{version}.json').read_text(encoding='utf-8'))
    return {(r['mode'], r['format']): r for r in data['rows']}, data['openai_agents']


class ShapeTest(unittest.TestCase):
    def test_text_of_handles_every_shape(self):
        self.assertEqual(text_of(TEXT), TEXT)
        self.assertEqual(text_of([{'role': 'user', 'content': TEXT}]), TEXT)
        self.assertEqual(text_of([{'role': 'user', 'content': [{'type': 'input_text', 'text': TEXT}]}]), TEXT)
        self.assertEqual(text_of([{'role': 'assistant', 'content': 'REFUND-ALL'}]), '')
        self.assertTrue(blocks_refund_all([{'role': 'user', 'content': TEXT}]))

    def test_0_29_default_differs_between_runners(self):
        r, v = rows('0.29.0')
        self.assertEqual(v, '0.29.0')
        self.assertEqual(r[('run', 'unset')]['guardrail_input_type'], 'str')
        self.assertEqual(r[('run_streamed', 'unset')]['guardrail_input_type'], 'list')
        self.assertFalse(r[('run_streamed', 'unset')]['naive_substring_check_hit'])
        self.assertEqual(len(r), 2)

    def test_0_30_formats(self):
        r, v = rows('0.30.0')
        self.assertEqual(v, '0.30.0')
        self.assertEqual(r[('run_streamed', 'unset')]['guardrail_input_type'], 'list')
        self.assertEqual({r[(m, 'preserve')]['guardrail_input_type'] for m in ('run', 'run_streamed')}, {'str'})
        self.assertEqual({r[(m, 'input_items')]['guardrail_input_type'] for m in ('run', 'run_streamed')}, {'list'})
        self.assertEqual(r[('run', 'input_items')]['value'], [{'content': TEXT, 'role': 'user'}])

    def test_live_probe_when_the_sdk_is_installed(self):
        try:
            import agents  # noqa: F401
        except ImportError:
            self.skipTest('openai-agents not installed')
        out = HERE / 'probe_rerun.json'
        subprocess.run([sys.executable, str(HERE / 'probe.py'), str(out)], check=True, capture_output=True, timeout=300)
        data = json.loads(out.read_text(encoding='utf-8'))
        out.unlink()
        got = {(x['mode'], x['format']): x['guardrail_input_type'] for x in data['rows']}
        self.assertEqual(got[('run', 'unset')], 'str')
        self.assertEqual(got[('run_streamed', 'unset')], 'list')


if __name__ == '__main__':
    unittest.main()
