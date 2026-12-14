"""Bound the decompressed size of a request body before it is materialized.

Author: Sandeep Belgavi. Companion to "MLflow 3.18.1 Caps Decompressed Trace Uploads:
Bound Inflation Before You Parse" on aicassindra.com.

Three decoders for a gzip, zlib or raw-deflate request body:

- one_shot: gzip.decompress / zlib.decompress, which build the whole output first.
- bounded: zlib.decompressobj with max_length = limit + 1, a budget shared across
  concatenated gzip members, and an end-of-stream check. This follows the approach
  described in MLflow pull request 28060; the code here is an original rewrite.
- per_member: the same cap applied to each gzip member separately, which a body made
  of many members walks around.

Run it to see output sizes, peak Python allocations (tracemalloc) and decisions for
synthetic telemetry bodies. Standard library only.
"""
from __future__ import annotations

import gzip
import json
import sys
import tracemalloc
import zlib


class TooLarge(Exception):
    """Decompressed body would exceed the limit (an HTTP 413 in a server)."""


class BadBody(Exception):
    """Body is not a complete stream in the declared encoding (an HTTP 400)."""


def _inflate(data: bytes, wbits: int, limit: int) -> tuple[bytes, bytes]:
    d = zlib.decompressobj(wbits)
    try:
        out = d.decompress(data, limit + 1)
    except zlib.error as exc:
        raise BadBody(str(exc)) from exc
    if len(out) > limit:
        raise TooLarge(f"more than {limit} bytes after decompression")
    if not d.eof:
        raise BadBody("incomplete or truncated compressed stream")
    return out, d.unused_data


def bounded(body: bytes, encoding: str, limit: int) -> bytes:
    if limit < 0:
        raise ValueError("limit must be non-negative; zlib treats max_length=0 as unlimited")
    if encoding == "gzip":
        parts, remaining = [], limit
        while body:
            out, body = _inflate(body, 16 + zlib.MAX_WBITS, remaining)
            parts.append(out)
            remaining -= len(out)
            body = body.lstrip(b"\x00")
        return b"".join(parts)
    if encoding == "deflate":
        try:
            return _inflate(body, zlib.MAX_WBITS, limit)[0]
        except BadBody:
            return _inflate(body, -zlib.MAX_WBITS, limit)[0]  # some clients send raw deflate
    if encoding in ("", "identity"):
        if len(body) > limit:
            raise TooLarge(f"more than {limit} bytes")
        return body
    raise BadBody(f"unsupported Content-Encoding {encoding!r}")


def per_member(body: bytes, limit: int) -> bytes:
    """The tempting bug: a fresh limit for every gzip member."""
    parts = []
    while body:
        out, body = _inflate(body, 16 + zlib.MAX_WBITS, limit)
        parts.append(out)
        body = body.lstrip(b"\x00")
    return b"".join(parts)


def one_shot(body: bytes, encoding: str) -> bytes:
    return gzip.decompress(body) if encoding == "gzip" else zlib.decompress(body)


def measure(fn, *args):
    tracemalloc.start()
    try:
        out = fn(*args)
        result = f"accepted {len(out):,} bytes"
    except TooLarge:
        result = "rejected: too large (413)"
    except (BadBody, EOFError, zlib.error, OSError) as exc:
        result = f"rejected: bad body (400): {type(exc).__name__}"
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return result, peak


def fixtures() -> dict[str, tuple[bytes, str]]:
    span = json.dumps({"case": "CASE-6120", "agent": "returns-desk", "step": "lookup_order", "ms": 41}).encode()
    normal = gzip.compress(b"\n".join([span] * 2000), mtime=0)
    bomb = gzip.compress(b"\0" * (64 * 1024 * 1024), compresslevel=9, mtime=0)
    member = gzip.compress(b"\0" * (900 * 1024), compresslevel=9, mtime=0)
    many_members = member * 40  # 40 members of 900 KiB each: about 35 MiB in total
    truncated = normal[:-12]
    return {
        "normal_trace_batch": (normal, "gzip"),
        "zero_bomb_64MiB": (bomb, "gzip"),
        "forty_members_900KiB": (many_members, "gzip"),
        "truncated_gzip": (truncated, "gzip"),
    }


def main() -> int:
    limit = 1024 * 1024  # 1 MiB, small so the example runs quickly
    rows = []
    for name, (body, enc) in fixtures().items():
        ratio = None
        try:
            ratio = round(len(gzip.decompress(body)) / len(body), 1)
        except Exception:
            pass
        r_bounded, p_bounded = measure(bounded, body, enc, limit)
        r_member, p_member = measure(per_member, body, limit)
        r_once, p_once = measure(one_shot, body, enc)
        rows.append({"fixture": name, "compressed_bytes": len(body), "expansion_ratio": ratio,
                     "bounded": r_bounded, "bounded_peak_mib": round(p_bounded / 2**20, 1),
                     "per_member_cap": r_member, "per_member_peak_mib": round(p_member / 2**20, 1),
                     "one_shot": r_once, "one_shot_peak_mib": round(p_once / 2**20, 1)})
    for r in rows:
        print(json.dumps(r))
    if len(sys.argv) > 1:
        with open(sys.argv[1], "w", encoding="utf-8") as fh:
            json.dump({"limit_bytes": limit, "python": sys.version.split()[0], "rows": rows}, fh, indent=1)
            fh.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
