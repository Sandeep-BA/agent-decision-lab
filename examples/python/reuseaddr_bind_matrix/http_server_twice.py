"""Two http.server.HTTPServer instances on one port on Windows. Author: Sandeep Belgavi.

HTTPServer sets allow_reuse_address = 1, so both sockets get SO_REUSEADDR.
Prints whether the second bind succeeds. Standard library only.
"""
import platform
import socket
import sys
from http.server import HTTPServer, BaseHTTPRequestHandler


def main() -> int:
    first = HTTPServer(('0.0.0.0', 0), BaseHTTPRequestHandler)
    port = first.server_address[1]
    try:
        second = HTTPServer(('0.0.0.0', port), BaseHTTPRequestHandler)
        result = 'second bind ok'
        second.server_close()
    except OSError as e:
        result = f'second bind failed: {e.errno}'
    first.server_close()
    print(f'{platform.system()} {platform.release()} Python {platform.python_version()}: '
          f'two HTTPServer on 0.0.0.0, same port: {result}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
