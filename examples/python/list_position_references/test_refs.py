"""Tests for the list reference companion. Author: Sandeep Belgavi."""
import unittest

import refs as r


class ReferenceTest(unittest.TestCase):
    def test_current_position_picks_other_cases(self):
        t = r.table()["current_position"]
        self.assertEqual(t["new_on_top"], {"wrong case": 5})
        self.assertEqual(t["resorted"], {"wrong case": 4, "right": 1})

    def test_shown_position_never_picks_another_case(self):
        for strategy in ("shown_position", "shown_and_checked"):
            self.assertFalse(any("wrong case" in c for c in r.table()[strategy].values()))

    def test_check_asks_only_when_the_picked_case_changed(self):
        t = r.table()["shown_and_checked"]
        self.assertEqual((t["picked_edited"], t["picked_closed"]), ({"asked": 5}, {"asked": 5}))
        self.assertEqual((t["none"], t["new_on_top"], t["resorted"]), ({"right": 5}, {"right": 5}, {"right": 5}))

    def test_labels_are_unique_in_a_conversation(self):
        lists = r.ShownLists()
        lists.show(r.BASE[:2])
        lists.show(r.BASE[2:4])
        now = dict(r.BASE)
        self.assertEqual(lists.pick("B2", now)["case"], "CASE-2004")
        self.assertEqual(lists.pick("2", now)["status"], "unknown_label")

    def test_gone_and_changed(self):
        lists = r.ShownLists()
        lists.show(r.BASE)
        now = dict(r.BASE)
        now["CASE-2002"] = 2
        del now["CASE-2003"]
        self.assertEqual([lists.pick(x, now)["status"] for x in ("A1", "A2", "A3")], ["ok", "changed", "gone"])


if __name__ == "__main__":
    unittest.main()
