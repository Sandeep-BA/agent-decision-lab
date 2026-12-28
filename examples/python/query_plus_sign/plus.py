"""Plus signs in query strings: writers, readers and one gateway in between. Author: Sandeep Belgavi."""
import hashlib
import hmac
import itertools
import json
import sys
from urllib.parse import parse_qs, quote, quote_plus, unquote, unquote_plus, urlencode

TEXTS = {"offset": "2026-12-28T10:00:00+05:30", "title": "C++ basics", "percent": "50% off", "literal": "a%2Bb", "plain": "atlas"}
UNRESERVED = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._~"


def write(text, writer):
    """pasted: the text goes into the URL and only a space is escaped, as a browser does. percent: %20 and %2B. form: + and %2B."""
    if writer == "pasted":
        return text.replace(" ", "%20")
    if writer == "percent":
        return quote(text, safe="")
    if writer == "form":
        return quote_plus(text, safe="")
    raise ValueError("writer")


def read(raw, reader):
    if reader == "form":
        return unquote_plus(raw)
    if reader == "percent":
        return unquote(raw)
    raise ValueError("reader")


GATEWAYS = {"none": None, "percent_to_form": ("percent", "form"), "form_to_percent": ("form", "percent"), "form_to_form": ("form", "form"), "decodes": ("form", "pasted")}


def run(text="offset", writer="pasted", gateway="none", reader="form"):
    if text not in TEXTS or gateway not in GATEWAYS:
        raise ValueError("text or gateway")
    sent = write(TEXTS[text], writer)
    step = GATEWAYS[gateway]
    received = write(read(sent, step[0]), step[1]) if step else sent
    got = read(received, reader)
    sign = lambda q: hmac.new(b"synthetic", ("q=" + q).encode(), hashlib.sha256).hexdigest()[:12]
    return {"text": TEXTS[text], "sent": sent, "received": received, "read": got, "same": got == TEXTS[text],
            "signature_raw": sign(sent) == sign(received), "signature_rebuilt": sign(sent) == sign(write(got, "percent"))}


def settings():
    for t, w, g, r in itertools.product(TEXTS, ("pasted", "percent", "form"), GATEWAYS, ("form", "percent")):
        yield {"text": t, "writer": w, "gateway": g, "reader": r}


if __name__ == "__main__":
    if "--vectors" in sys.argv:
        print(json.dumps([[x, [r["sent"], r["received"], r["read"], r["same"], r["signature_raw"], r["signature_rebuilt"]]] for x in settings() for r in [run(**x)]], separators=(",", ":")))
        sys.exit()
    v = TEXTS["title"]
    print("quote", quote(v), "| quote_plus", quote_plus(v), "| urlencode", urlencode({"q": v}))
    print("parse_qs", {q: parse_qs("q=" + q)["q"][0] for q in ("a+b", "a%20b", "a%2Bb")}, "| unquote", {q: unquote(q) for q in ("a+b", "a%20b", "a%2Bb")})
    for w, r in itertools.product(("pasted", "percent", "form"), ("form", "percent")):
        print(f"{w:8} -> {r:8}", [repr(run(t, w, "none", r)["read"]) if not run(t, w, "none", r)["same"] else "ok" for t in TEXTS])
    print("wrong of", len(list(settings())), ":", sum(not run(**x)["same"] for x in settings()))
    for g in GATEWAYS:
        rows = [run(t, w, g, "form") for t in TEXTS for w in ("percent", "form")]
        print(f"gateway {g:16} wrong {sum(not r['same'] for r in rows)} of {len(rows)}; raw signature broken {sum(not r['signature_raw'] for r in rows)}")
