"""Three local upload servers that treat `Expect: 100-continue` differently. Author: Sandeep Belgavi.

Original teaching example; loopback only, synthetic bodies. Standard library only.

never_answers  HTTP/1.0 handler. Python's http.server only answers an expectation when both the request and the
               server speak HTTP/1.1, so it stays silent and reads the body whenever the client sends it.
sends_100      HTTP/1.1 handler. http.server sends `100 Continue` before the handler reads the body.
rejects_early  HTTP/1.1 handler that checks Content-Length against a limit in handle_expect_100 and answers 413
               without asking for the body, so a client that waits never sends it. A request without the
               expectation is still refused with 413, but only after the whole body has arrived.
"""
import http.server
import threading
import time

MODES = ('never_answers', 'sends_100', 'rejects_early')
UPLOAD_LIMIT = 1_500_000


def make_handler(mode):
    class Upload(http.server.BaseHTTPRequestHandler):
        protocol_version = 'HTTP/1.0' if mode == 'never_answers' else 'HTTP/1.1'
        seen = []

        def handle_expect_100(self):
            if mode == 'rejects_early' and int(self.headers.get('Content-Length', 0)) > UPLOAD_LIMIT:
                self.send_response(413)
                self.send_header('Content-Length', '0')
                self.send_header('Connection', 'close')
                self.end_headers()
                Upload.seen.append({'expect': self.headers.get('Expect'), 'body_bytes_read': 0, 'answered': 413})
                return False
            return super().handle_expect_100()

        def do_POST(self):
            n = int(self.headers.get('Content-Length', 0))
            t0 = time.perf_counter()
            got = len(self.rfile.read(n))
            code = 413 if mode == 'rejects_early' and n > UPLOAD_LIMIT else 201   # the limit still applies without Expect
            Upload.seen.append({'expect': self.headers.get('Expect'), 'body_bytes_read': got,
                                'body_read_s': round(time.perf_counter() - t0, 3), 'answered': code})
            body = b'stored\n' if code == 201 else b''
            self.send_response(code)
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    return Upload


class QuietServer(http.server.ThreadingHTTPServer):
    def handle_error(self, request, client_address):
        pass   # a client that stops after the headers aborts the connection; that is expected here


def start(mode):
    """Start a server on an ephemeral loopback port; returns (server, handler class)."""
    assert mode in MODES, mode
    handler = make_handler(mode)
    srv = QuietServer(('127.0.0.1', 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, handler
