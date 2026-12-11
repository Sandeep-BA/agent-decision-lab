"""Tests for the root-path guard probe. Needs starlette==1.10.0. Author: Sandeep Belgavi."""
import asyncio, json, pathlib, unittest
import guard_probe as g

class GuardTests(unittest.TestCase):
    def status(self, mode, root, path):
        return asyncio.run(g.call(g.guard(g.router, mode), root, path))
    def test_string_prefix_bypass(self):
        self.assertEqual(self.status("removeprefix", "/v", "/v1/models"), 200)
        self.assertEqual(self.status("segment", "/v", "/v1/models"), 401)
    def test_trailing_slash_root_path(self):
        self.assertEqual(self.status("removeprefix", "/v1/", "/v1/models"), 200)
        self.assertEqual(self.status("segment", "/v1/", "/v1/models"), 401)
    def test_segment_boundary_root_path_still_guarded(self):
        self.assertEqual(self.status("removeprefix", "/api", "/api/v1/models"), 401)
        self.assertEqual(self.status("segment", "/api", "/api/v1/models"), 401)
    def test_unguarded_route_open(self):
        self.assertEqual(self.status("segment", "/v", "/health"), 200)
    def test_recorded_table(self):
        exp = json.loads(pathlib.Path(__file__).with_name("expected_output.json").read_text())
        bypass = [r for r in exp["rows"] if r["removeprefix"] == 200 and r["segment"] == 401]
        self.assertEqual([(r["root_path"], r["path"]) for r in bypass], [("/v", "/v1/models"), ("/v1/", "/v1/models")])

if __name__ == "__main__":
    unittest.main()
