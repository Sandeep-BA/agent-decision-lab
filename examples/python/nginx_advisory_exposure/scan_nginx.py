"""Map an nginx configuration to the conditions named in the 9 December 2026 security fixes (1.31.11 / 1.30.9).

Author: Sandeep Belgavi. Reads `nginx -T` output or a config tree and reports which advisory conditions the
configuration appears to meet. It does not test exploitability and it does not replace upgrading: every
condition comes from the CHANGES entries for nginx 1.31.11, and some (TLS 1.3 keepalive) apply to almost
any TLS server. Directive matching is line-based and ignores `include` resolution unless you pass `nginx -T`.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

FIXED = {"mainline": (1, 31, 11), "stable": (1, 30, 9)}


def directives(text: str) -> list[tuple[str, str]]:
    """Split into statements on ';', '{' and '}' after removing comments (quoted '#' is not handled)."""
    body = "\n".join(raw.split("#", 1)[0] for raw in text.splitlines())
    out = []
    for stmt in re.split(r"[;{}]", body):
        m = re.match(r"([a-z_0-9]+)\s*(.*)$", " ".join(stmt.split()))
        if m:
            out.append((m.group(1), m.group(2)))
    return out


def has(ds, name, pred=lambda v: True):
    return [v for n, v in ds if n == name and pred(v)]


def assess(text: str) -> list[dict]:
    ds = directives(text)
    tls = bool(has(ds, "listen", lambda v: " ssl" in f" {v}" or "quic" in v)) or bool(has(ds, "ssl_certificate"))
    tls13_off = bool(has(ds, "ssl_protocols")) and not any("TLSv1.3" in v for v in has(ds, "ssl_protocols"))
    http3 = bool(has(ds, "listen", lambda v: "quic" in v)) or bool(has(ds, "http3", lambda v: v.startswith("on")))
    ocsp = bool(has(ds, "ssl_stapling", lambda v: v.startswith("on"))) or bool(has(ds, "ssl_ocsp", lambda v: not v.startswith("off")))
    underscores = bool(has(ds, "underscores_in_headers", lambda v: v.startswith("on")))
    cgi_like = [n for n in ("fastcgi_pass", "scgi_pass", "uwsgi_pass") if has(ds, n)]
    var_paths = has(ds, "root", lambda v: "$" in v) + has(ds, "alias", lambda v: "$" in v)
    doc_root_used = "$document_root" in text
    subrequests = [n for n in ("auth_request", "mirror", "ssi", "add_before_body", "add_after_body") if has(ds, n)]
    mp4 = bool(has(ds, "mp4"))
    rows = [
        ("CVE-2026-137663", "use-after-free if a subrequest is created while discarding the request body",
         bool(subrequests), f"subrequest directives: {', '.join(subrequests) or 'none found'}"),
        ("CVE-2026-141128", "segfault with TLSv1.3 when a connection goes keepalive with a pending write",
         tls and not tls13_off, "TLS listener with TLSv1.3 allowed" if tls and not tls13_off else "no TLSv1.3 listener found"),
        ("CVE-2026-141132", "buffer overflow with underscores_in_headers when proxying to FastCGI, SCGI or uwsgi",
         underscores and bool(cgi_like), f"underscores_in_headers on: {underscores}; backends: {', '.join(cgi_like) or 'none'}"),
        ("CVE-2026-141133", "memory disclosure via $document_root when root or alias use variables that may contain NUL",
         bool(var_paths) and doc_root_used, f"root/alias with variables: {len(var_paths)}; $document_root used: {doc_root_used}"),
        ("CVE-2026-141135", "use-after-free in HTTP/3 with OCSP stapling or ssl_ocsp",
         http3 and ocsp, f"HTTP/3: {http3}; OCSP stapling or ssl_ocsp: {ocsp}"),
        ("CVE-2026-141138", "buffer overflow in ngx_http_mp4_module on a crafted mp4 file",
         mp4, "mp4 directive present" if mp4 else "mp4 directive not found"),
    ]
    return [{"cve": c, "condition": d, "config_meets_condition": hit, "evidence": e} for c, d, hit, e in rows]


def version_fixed(version: str) -> bool:
    v = tuple(int(x) for x in version.split("."))
    branch = "stable" if v[1] % 2 == 0 else "mainline"
    return v >= FIXED[branch] if v[:2] == FIXED[branch][:2] else v[:2] > FIXED[branch][:2]


if __name__ == "__main__":
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("samples/store_front.conf")
    text = "\n".join(p.read_text(encoding="utf-8") for p in sorted(src.rglob("*.conf"))) if src.is_dir() else src.read_text(encoding="utf-8")
    print(json.dumps(assess(text), indent=2))
