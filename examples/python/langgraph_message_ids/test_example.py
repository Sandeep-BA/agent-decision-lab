"""Author: Sandeep Belgavi. The installed LangGraph version must behave as recorded for that version."""
import json
import unittest
from pathlib import Path

HERE = Path(__file__).parent

try:
    import example
except ImportError:
    example = None


@unittest.skipIf(example is None, "pip install -r requirements-1.2.25.txt (or -1.2.24) to run")
class MessageIds(unittest.TestCase):
    def test_matches_recorded_behaviour_for_installed_version(self):
        got = example.probe()
        recorded = HERE / f"expected-{got['langgraph']}.json"
        if not recorded.exists():
            self.skipTest(f"no recording for langgraph {got['langgraph']}")
        self.assertEqual(got, json.loads(recorded.read_text(encoding="utf-8")))

    def test_regenerated_reply_gets_a_new_id_in_every_version(self):
        # Replaying from the input checkpoint re-runs the node: a new message, so a new id. Not a bug.
        self.assertFalse(example.probe()["reply_id_kept_on_replay"])


class Recordings(unittest.TestCase):
    def test_difference_between_versions(self):
        old = json.loads((HERE / "expected-1.2.24.json").read_text(encoding="utf-8"))
        new = json.loads((HERE / "expected-1.2.25.json").read_text(encoding="utf-8"))
        changed = sorted(k for k in old if k != "langgraph" and old[k] != new[k])
        self.assertEqual(changed, ["streamed_reply_has_id", "streamed_reply_id_equals_saved", "user_id_kept_on_replay"])


if __name__ == "__main__":
    unittest.main()
