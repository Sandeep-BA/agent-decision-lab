"""Offline tests for the claim-check example. Author: Sandeep Belgavi."""
import hashlib, unittest
import example as ex


class ClaimCheckTest(unittest.TestCase):
    def setUp(self):
        self.out = ex.scenario()

    def test_message_carries_a_small_claim_not_the_document(self):
        self.assertLess(self.out['message_bytes'], 600)
        self.assertGreater(self.out['attachment_bytes'], 100_000)
        self.assertEqual(self.out['claim_fields'], ['bytes', 'media_type', 'ref', 'sha256'])

    def test_owner_can_resolve(self):
        self.assertTrue(self.out['owner_fetch'])

    def test_reference_from_another_case_is_refused_for_this_principal(self):
        self.assertEqual(self.out['cross_case_fetch'], {'ok': False, 'reason': 'not_authorized_for_case'})

    def test_guessed_and_tampered_references_are_refused(self):
        self.assertEqual(self.out['guessed_ref']['reason'], 'unknown_reference')
        self.assertEqual(self.out['tampered']['reason'], 'hash_mismatch')

    def test_retention_shorter_than_replay_horizon_breaks_replay(self):
        self.assertEqual(self.out['replay_after_retention']['reason'], 'retention_ended')
        self.assertTrue(self.out['replay_with_sized_retention'])
        self.assertEqual(ex.retention_days(workflow_max_days=14, replay_days=60, dispute_days=120), 120)

    def test_small_attachments_stay_inline_and_size_limit_per_step(self):
        store = ex.ClaimStore()
        msg = ex.make_message(store, 'CASE-1', 'note', b'short text', retain_days=1)
        self.assertIn('attachment_inline', msg)
        claim = store.put(b'y' * 5000, case='CASE-1', media_type='text/plain', retain_days=1)
        r = store.resolve(claim['ref'], principal_cases={'CASE-1'}, expect_sha256=hashlib.sha256(b'y' * 5000).hexdigest(), max_bytes=1000)
        self.assertEqual(r['reason'], 'too_large_for_this_step')

    def test_every_resolution_is_audited(self):
        self.assertEqual(self.out['audit_results'], ['ok', 'not_authorized_for_case', 'unknown_reference', 'hash_mismatch'])


if __name__ == '__main__':
    unittest.main()
