"""Tests for every table cell and for the probe against a local stand-in. Author: Sandeep Belgavi.

The stand-in implements the table itself, so these tests show the probe logic
works; they do not show that SGLang behaves this way.
"""
import secrets, threading, unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from authtable import decide
from demo import RESULTS
from route_probe import DEFAULT_ROUTES, probe


class TableTests(unittest.TestCase):
    def test_every_cell(self):
        t = RESULTS["table"]
        self.assertEqual(t["none"], {"normal": "open", "admin_optional": "open", "admin_force": "403 always"})
        self.assertEqual(t["api_key_only"], {"normal": "api key", "admin_optional": "api key", "admin_force": "403 always"})
        self.assertEqual(t["admin_key_only"], {"normal": "open", "admin_optional": "admin key", "admin_force": "admin key"})
        self.assertEqual(t["both"], {"normal": "api key", "admin_optional": "admin key", "admin_force": "admin key"})

    def test_api_key_no_longer_unlocks_admin_force(self):
        api, admin = secrets.token_hex(8), secrets.token_hex(8)
        self.assertEqual(decide("admin_force", api, admin, api), 401)
        self.assertEqual(decide("normal", api, admin, admin), 401)

    def test_admin_only_config_is_an_error(self):
        self.assertTrue(any(f.startswith("error: admin key without API key") for f in RESULTS["findings"]["admin_key_only"]))
        self.assertFalse(any(f.startswith("error") for f in RESULTS["findings"]["both"]))


class ProbeTests(unittest.TestCase):
    def run_probe(self, api, admin):
        levels = {path: lvl for lvl, (_, path) in DEFAULT_ROUTES.items()}

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                self.rfile.read(int(self.headers.get("Content-Length", 0)))
                auth = self.headers.get("Authorization", "")
                token = auth[7:] if auth.startswith("Bearer ") else None
                self.send_response(decide(levels[self.path], api, admin, token))
                self.end_headers()

            do_GET = do_POST

            def log_message(self, *args):
                pass

        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            return probe(f"http://127.0.0.1:{server.server_port}", api, admin)
        finally:
            server.shutdown()

    def test_probe_matches_for_each_config(self):
        for api, admin in [(None, None), (secrets.token_hex(8), None), (None, secrets.token_hex(8)), (secrets.token_hex(8), secrets.token_hex(8))]:
            rows = self.run_probe(api, admin)
            self.assertEqual(len(rows), 9)
            self.assertTrue(all(r["match"] for r in rows), rows)


if __name__ == "__main__":
    unittest.main()
