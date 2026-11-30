"""Tests for memory provenance review and per-page writers. Author: Sandeep Belgavi."""
import copy, unittest
import example as X


class MemoryReviewTest(unittest.TestCase):
    def test_review_flags_the_wrong_and_the_unsourced_note(self):
        v = {r['id']: r['verdict'] for r in X.review(X.NOTES, X.TRANSCRIPTS)}
        self.assertEqual([k for k, s in v.items() if s == 'supported'], ['N1', 'N2', 'N4'])
        self.assertTrue(v['N3'].startswith('flag: claim says Lantern'))
        self.assertEqual(v['N5'], 'flag: no source cited')

    def test_quote_must_be_on_the_cited_line(self):
        notes = copy.deepcopy(X.NOTES[:1])
        notes[0]['source'] = ['CASE-5101', 2]
        self.assertEqual(X.review(notes, X.TRANSCRIPTS)[0]['verdict'], 'flag: quote not on the cited line')

    def test_changed_policy_is_caught_on_the_next_review(self):
        t = copy.deepcopy(X.TRANSCRIPTS)
        t['CASE-5101'][1] = 'Policy check: Lantern Press accepts returns within 21 days of delivery.'
        self.assertEqual(X.review(X.NOTES[:1], t)[0]['verdict'], 'flag: quote not on the cited line')

    def test_index_keeps_only_supported_notes_and_fits(self):
        i = X.always_loaded_index(X.NOTES)
        self.assertEqual(len(i['lines']), 3)
        self.assertTrue(i['within_budget'])
        self.assertNotIn('30 days', i['lines'][1])

    def test_shared_table_loses_facts_pages_do_not(self):
        self.assertEqual(X.concurrent_writers(True), {'pages': 1, 'facts_kept': 6, 'facts_expected': 18})
        self.assertEqual(X.concurrent_writers(False), {'pages': 6, 'facts_kept': 18, 'facts_expected': 18})

    def test_loss_is_not_a_seed_accident(self):
        kept = [X.concurrent_writers(True, seed=s)['facts_kept'] for s in range(20)]
        self.assertTrue(all(k < 18 for k in kept))


if __name__ == '__main__':
    unittest.main()
