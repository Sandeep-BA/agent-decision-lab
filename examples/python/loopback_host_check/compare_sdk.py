"""Call the SDK token-endpoint check directly; sends nothing. Author: Sandeep Belgavi."""
import json, anthropic
from anthropic.lib.credentials._constants import _require_https
from anthropic import CredentialsError
urls = ["https://auth.example.com/token", "http://localhost:8080", "http://127.0.0.1:9000", "http://[::1]:8080",
        "http://localhost.example.com", "http://localhost@example.com", "http://127.0.0.1.example.net",
        "http://user@localhost:8080", "http://LOCALHOST:8080", "http://localhost", "http://[::1].example.com"]
out = {}
for u in urls:
    try:
        _require_https(u, field="base_url"); out[u] = "accepted"
    except CredentialsError:
        out[u] = "rejected"
    except Exception as e:
        out[u] = "error:" + type(e).__name__
print(json.dumps({"version": anthropic.__version__, "results": out}, indent=1))
