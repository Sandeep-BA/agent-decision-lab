"""Tests: what the backend receives before and after the fix, in the model and over loopback HTTP. Author: Sandeep Belgavi."""
import json
import unittest
import urllib.request

from header_model import (APPS, CLUSTER_NAME, CLUSTER_URL, GROUPS, PROJECT, USER_ID, USERNAME, USERS, forged,
                          prepare_after, prepare_before)
from proxy_stub import start


class ModelTest(unittest.TestCase):
    def test_local_account_forged_groups(self):
        h = forged({GROUPS: ['refunds-approvers']})
        self.assertEqual(prepare_before(h, USERS['geetha'], APPS['by-name'])[GROUPS], ['refunds-approvers'])
        self.assertNotIn(GROUPS, prepare_after(h, USERS['geetha'], APPS['by-name']))

    def test_sso_user_hides_the_bug(self):
        h = forged({GROUPS: ['refunds-approvers']})
        for prep in (prepare_before, prepare_after):
            self.assertEqual(prep(h, USERS['jenya'], APPS['by-name'])[GROUPS], ['support'])

    def test_target_cluster_headers(self):
        h = forged({CLUSTER_URL: ['https://10.0.0.9:6443']})
        self.assertEqual(prepare_before(h, USERS['geetha'], APPS['by-name'])[CLUSTER_URL], ['https://10.0.0.9:6443'])
        self.assertNotIn(CLUSTER_URL, prepare_after(h, USERS['geetha'], APPS['by-name']))
        h = forged({CLUSTER_NAME: ['other-cluster']})
        self.assertEqual(prepare_before(h, USERS['geetha'], APPS['by-server'])[CLUSTER_NAME], ['other-cluster'])
        self.assertNotIn(CLUSTER_NAME, prepare_after(h, USERS['geetha'], APPS['by-server']))

    def test_anonymous_username(self):
        h = forged({USERNAME: ['admin'], USER_ID: ['admin']})
        self.assertEqual(prepare_before(h, USERS['anonymous'], APPS['by-name'])[USERNAME], ['admin'])
        after = prepare_after(h, USERS['anonymous'], APPS['by-name'])
        self.assertNotIn(USERNAME, after); self.assertNotIn(USER_ID, after)

    def test_repeated_project_collapsed(self):
        h = forged({PROJECT: ['helpdesk', 'platform']})
        self.assertEqual(prepare_before(h, USERS['geetha'], APPS['by-name'])[PROJECT], ['helpdesk', 'platform'])
        self.assertEqual(prepare_after(h, USERS['geetha'], APPS['by-name'])[PROJECT], ['helpdesk'])


class LoopbackTest(unittest.TestCase):
    def fetch(self, mode):
        proxy, backend = start(mode, 'geetha', 'by-name')
        try:
            req = urllib.request.Request(f'http://127.0.0.1:{proxy.server_address[1]}/', headers={GROUPS: 'refunds-approvers'})
            with urllib.request.urlopen(req, timeout=5) as r:
                return json.loads(r.read())
        finally:
            proxy.shutdown(); backend.shutdown(); proxy.server_close(); backend.server_close()

    def test_on_the_wire(self):
        self.assertEqual(self.fetch('before').get(GROUPS), ['refunds-approvers'])
        self.assertIsNone(self.fetch('after').get(GROUPS))


if __name__ == '__main__':
    unittest.main()
