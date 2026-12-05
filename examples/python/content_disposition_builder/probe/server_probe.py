"""Author: Sandeep Belgavi. Python-side Content-Disposition probes (stdlib only)."""
import email.message, email.policy, http.client, http.server, io, json, sys, urllib.parse, wsgiref.headers

out = {"python": sys.version.split()[0]}
long = next(r for r in json.load(open(sys.argv[1] if len(sys.argv) > 1 else 'probe/chrome-results-2026-12-05.json', encoding="utf-8"))["results"] if r["name"] == "long_name")
out["chrome_long_name_len"] = len(long["suggested"])

# 1. http.server writes header values without validating CR/LF
class H(http.server.BaseHTTPRequestHandler):
    def __init__(self):
        self.request_version = "HTTP/1.1"; self._headers_buffer = []; self.wfile = io.BytesIO()
h = H()
h.send_header("Content-Disposition", 'attachment; filename="a.pdf"\r\nSet-Cookie: session=forged')
h.end_headers()
out["http_server_raw"] = h.wfile.getvalue().decode()

# 2. http.client rejects it on the client side
c = http.client.HTTPConnection("bookstore.test")
c._HTTPConnection__state = http.client._CS_REQ_STARTED
c._buffer = []
try:
    c.putheader("X-Name", 'a\r\nInjected: 1'); out["http_client"] = "accepted"
except ValueError as e:
    out["http_client"] = f"ValueError: {e}"

# 3. wsgiref Headers
try:
    hh = wsgiref.headers.Headers([]); hh.add_header("Content-Disposition", "attachment", filename='a.pdf"\r\nX: 1')
    out["wsgiref"] = str(hh)
except Exception as e:
    out["wsgiref"] = f"{type(e).__name__}: {e}"

# 4. email.message builds RFC 2231 parameters for non-ASCII
m = email.message.EmailMessage()
m["Content-Disposition"] = "attachment"
m.set_param("filename", "Géetha return.pdf", header="Content-Disposition")
out["email_set_param"] = m["Content-Disposition"]
m2 = email.message.Message()
m2["Content-Disposition"] = "attachment"
m2.set_param("filename", ("utf-8", "", "Géetha return.pdf"), header="Content-Disposition")
out["email_legacy_rfc2231"] = m2["Content-Disposition"]
out["urllib_quote"] = urllib.parse.quote("Géetha return.pdf", safe="")

# 5. parsing: which name does get_filename prefer?
m3 = email.message_from_string('Content-Disposition: attachment; filename="return.pdf"; filename*=UTF-8\'\'G%C3%A9etha%20return.pdf\n\nx', policy=email.policy.default)
out["email_get_filename_both"] = m3.get_filename()
print(json.dumps(out, ensure_ascii=False, indent=1))
