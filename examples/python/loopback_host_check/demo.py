"""Compare the prefix check with the parsed-host check. Author: Sandeep Belgavi."""
import json
from loopback import allow_cleartext, prefix_check

URLS = ["https://auth.example.com/token", "http://localhost:8080", "http://localhost.example.com", "http://localhost@example.com",
        "http://127.0.0.1.example.net", "http://user@localhost:8080", "http://[::1]:8080"]

if __name__ == "__main__":
    print(json.dumps({u: {"prefix_check": prefix_check(u), "parsed_host": allow_cleartext(u)} for u in URLS}, indent=1))
