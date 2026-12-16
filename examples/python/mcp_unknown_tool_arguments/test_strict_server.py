"""Tests: default SDK behaviour (recorded in the guide) and the strict server, through an in-process MCP client.

Author: Sandeep Belgavi. Requires the pinned mcp and pydantic versions in requirements.txt.
"""
import asyncio
import unittest

from mcp import Client

import extra_args_probe as probe
import strict_server as strict


def call(server, name, args):
    async def go():
        async with Client(server) as c:
            r = await c.call_tool(name, args)
            return r.is_error, ' '.join(getattr(b, 'text', '') for b in r.content)
    return asyncio.run(go())


class DefaultSdkTest(unittest.TestCase):
    def setUp(self):
        probe.calls.clear()

    def test_misspelled_key_is_ignored_and_default_runs(self):
        for key in ('notify_custmer', 'notifyCustomer'):
            probe.calls.clear()
            is_error, _ = call(probe.server, 'close_case', {'case_id': 'CASE-1042', key: False})
            self.assertFalse(is_error)
            self.assertTrue(probe.calls[-1]['notify_customer'])

    def test_string_false_is_coerced(self):
        call(probe.server, 'close_case', {'case_id': 'CASE-1042', 'notify_customer': 'false'})
        self.assertIs(probe.calls[-1]['notify_customer'], False)

    def test_nested_strict_model(self):
        is_error, text = call(probe.server, 'issue_refund', {'args': {'case_id': 'CASE-1043', 'amount': 12.5, 'notify_custmer': False}})
        self.assertTrue(is_error)
        self.assertIn('Extra inputs are not permitted', text)
        is_error, _ = call(probe.server, 'issue_refund', {'args': {'case_id': 'CASE-1043', 'amount': 12.5}, 'dry_run': True})
        self.assertFalse(is_error)   # the outer object is still open


class StrictServerTest(unittest.TestCase):
    def setUp(self):
        strict.calls.clear()

    def test_unknown_key_rejected_with_hint(self):
        is_error, text = call(strict.server, 'close_case', {'case_id': 'CASE-1042', 'notify_custmer': False})
        self.assertTrue(is_error)
        self.assertIn("'notify_custmer': ['notify_customer']", text)
        self.assertEqual(strict.calls, [])   # the tool never ran

    def test_correct_call_still_works(self):
        is_error, _ = call(strict.server, 'close_case', {'case_id': 'CASE-1042', 'notify_customer': True})
        self.assertFalse(is_error)
        self.assertEqual(strict.calls, [{'case_id': 'CASE-1042', 'notify_customer': True}])

    def test_schema_is_closed(self):
        async def go():
            async with Client(strict.server) as c:
                return (await c.list_tools()).tools[0].input_schema
        self.assertIs(asyncio.run(go()).get('additionalProperties'), False)


if __name__ == '__main__':
    unittest.main()
