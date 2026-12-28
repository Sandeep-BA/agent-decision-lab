# fastapi_mcp_boundary

**Author: Sandeep Belgavi**

Companion to the guide *FastAPI 0.169 app.mcp(): Your API Key Dependency Does Not Protect Tools* on aicassindra.com
(https://aicassindra.com/blogs/mcp/fastapi_0_169_app_mcp_auth_boundary.html).

`probe.py` builds one application with a global key dependency, one route and four MCP tools, and calls it over HTTP and as an MCP client inside the process, first without and then with a token verifier.

All data is synthetic. No secrets are needed; `.env.example` holds no credentials.

Files: probe.py, measured_0.169.1.json, test_measured.py, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer (recorded with 3.13) and the packages in requirements.txt.

## Run

```
python -m unittest -v
pip install -r requirements.txt
python probe.py
```

## Expected output

`measured_0.169.1.json`: the route answers 401 without a key while the tool returns the stock; with `auth=` set, the MCP path answers 401.

## Tests

Five tests read the recorded run: route and tool, the verifier, middleware, the exposed argument, and host, origin and masked errors.

## Limitations

- `StaticTokenVerifier` is for tests. Use a verifier for your identity provider in production.
- The key and the token are random and new for every run.
- In-process transport; no public host, proxy or TLS was tested.
