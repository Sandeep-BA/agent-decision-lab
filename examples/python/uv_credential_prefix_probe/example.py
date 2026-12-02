"""Author: Sandeep Belgavi.

uv 0.13.10 versus 0.13.11: which Basic credential reaches a nested index path on the same origin.
Starts a local PEP 503 index on 127.0.0.1 that needs user `team` under /team/ and user `private`
under /team/private/, serves one wheel (shelfnote) only from the private index, and runs
`uv pip compile` with both releases (downloaded with pinned SHA-256) against two download
layouts. Passwords are random per run; nothing leaves the machine except the two downloads.
"""
import base64
import hashlib
import http.server
import io
import json
import os
import platform
import secrets
import subprocess
import sys
import tarfile
import tempfile
import threading
import urllib.request
import zipfile
from pathlib import Path

HERE = Path(__file__).parent
VERSIONS = ("0.13.10", "0.13.11")
# Published uv-<target>.sha256 files on the astral-sh/uv releases.
SHA256 = {
    ("0.13.10", "x86_64-pc-windows-msvc.zip"): "297b3881fe1adfb922becc2c1613202abb41dc83ea5ff43d472aa087ca1f8683",
    ("0.13.10", "x86_64-unknown-linux-gnu.tar.gz"): "bf65ac1a0af10f92c522d91ac096c7c0a39657647b155577e7836c2cbbb4526c",
    ("0.13.10", "aarch64-unknown-linux-gnu.tar.gz"): "14590f644805a6234ffe071154340669e38137f38e60aa9629690119704107d2",
    ("0.13.10", "aarch64-apple-darwin.tar.gz"): "e419bf07533bdbf48795fc793601c834dd79db57a8c49ce8e25cfe3a8639958d",
    ("0.13.10", "x86_64-apple-darwin.tar.gz"): "153e03197588204c04fc4c81cc4bafbfa4280222a385e4ee36a87aeec0ae63b4",
    ("0.13.11", "x86_64-pc-windows-msvc.zip"): "a3d41202a941be98284f1bd00dd469e9a2450e2207885b1db85b8680ba843b8b",
    ("0.13.11", "x86_64-unknown-linux-gnu.tar.gz"): "302504ac093f11a479d0618c2ebacd08ebeae16eb396b95a306a303a1a5ae6e3",
    ("0.13.11", "aarch64-unknown-linux-gnu.tar.gz"): "93abb5e26e6230ed38085027eb0bea73304c157d0313607a662bc92dbdd1b64c",
    ("0.13.11", "aarch64-apple-darwin.tar.gz"): "616883f2325f29ae6788147da00ad262cadd54eae17c8c79c61f848697deefbd",
    ("0.13.11", "x86_64-apple-darwin.tar.gz"): "f93134a5a7dd5b7f157e90c7ba1658576f8dabeb30783f24db33d933dae92ac7",
}
LAYOUTS = ("/team/private/simple/shelfnote/", "/team/private/files/")
WHEEL_NAME = "shelfnote-0.1.0-py3-none-any.whl"


def expected_credential(url_path, scopes):
    """Pick the credential whose path prefix is the longest match for url_path."""
    best, best_len = None, -1
    for prefix, user in scopes.items():
        p = prefix.rstrip("/")
        if (url_path == p or url_path.startswith(p + "/")) and len(p) > best_len:
            best, best_len = user, len(p)
    return best


# The prefixes uv caches for the two index URLs: each index URL and the index root without /simple.
SCOPES = {"/team": "team", "/team/private": "private", "/team/private/simple": "private"}


def build_wheel():
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("shelfnote/__init__.py", "X = 1\n")
        z.writestr("shelfnote-0.1.0.dist-info/METADATA", "Metadata-Version: 2.1\nName: shelfnote\nVersion: 0.1.0\n")
        z.writestr("shelfnote-0.1.0.dist-info/WHEEL", "Wheel-Version: 1.0\nGenerator: example\nRoot-Is-Purelib: true\nTag: py3-none-any\n")
        z.writestr("shelfnote-0.1.0.dist-info/RECORD", "")
    return b.getvalue()


class Index:
    """A local index that records which user each request carried. Synthetic random passwords."""

    def __init__(self):
        self.users = {"team": secrets.token_hex(8), "private": secrets.token_hex(8)}
        self.wheel = build_wheel()
        self.log, self.files_prefix = [], LAYOUTS[0]
        index = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_HEAD(self):
                self.do_GET(head=True)

            def do_GET(self, head=False):
                path = self.path.split("?")[0]
                header = self.headers.get("Authorization", "")
                user = base64.b64decode(header.split()[1]).decode().split(":")[0] if header.startswith("Basic ") else None
                need = expected_credential(path, SCOPES)
                good = header == "Basic " + base64.b64encode(f"{need}:{index.users[need]}".encode()).decode()
                index.log.append({"path": path, "user_sent": user, "needed": need, "status": 200 if good else 401})
                if not good:
                    self.send_response(401)
                    self.send_header("WWW-Authenticate", 'Basic realm="shelf"')
                    self.end_headers()
                    return
                if path == index.files_prefix + WHEEL_NAME:
                    body, ctype = index.wheel, "application/octet-stream"
                elif path == "/team/private/simple/shelfnote/":
                    digest = hashlib.sha256(index.wheel).hexdigest()
                    body = (f'<html><body><a href="{index.files_prefix}{WHEEL_NAME}#sha256={digest}">{WHEEL_NAME}</a>'
                            "</body></html>").encode()
                    ctype = "text/html"
                else:
                    self.send_response(404)
                    self.end_headers()
                    return
                self.send_response(200)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                if not head:
                    self.wfile.write(body)

        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def url(self, user, path):
        return f"http://{user}:{self.users[user]}@127.0.0.1:{self.port}{path}"

    def close(self):
        self.server.shutdown()


def target():
    system, machine = platform.system(), platform.machine().lower()
    arch = "aarch64" if machine in ("arm64", "aarch64") else "x86_64"
    return {"Windows": f"{arch}-pc-windows-msvc.zip", "Linux": f"{arch}-unknown-linux-gnu.tar.gz",
            "Darwin": f"{arch}-apple-darwin.tar.gz"}[system]


def ensure_uv(version):
    name = target()
    dest = HERE / ".uv" / version
    exe = dest / ("uv.exe" if name.endswith(".zip") else "uv")
    if exe.exists():
        return str(exe)
    url = f"https://github.com/astral-sh/uv/releases/download/{version}/uv-{name}"
    data = urllib.request.urlopen(url, timeout=120).read()
    if hashlib.sha256(data).hexdigest() != SHA256[(version, name)]:
        raise SystemExit(f"checksum mismatch for {url}")
    dest.mkdir(parents=True, exist_ok=True)
    if name.endswith(".zip"):
        zipfile.ZipFile(io.BytesIO(data)).extractall(dest)
    else:
        with tarfile.open(fileobj=io.BytesIO(data)) as t:
            for m in t.getmembers():
                if m.isfile() and Path(m.name).name == "uv":
                    exe.write_bytes(t.extractfile(m).read())
        exe.chmod(0o755)
    return str(exe)


def run_uv(uv, index, work):
    (work / "req.in").write_text("shelfnote\n", encoding="utf-8")
    env = {k: v for k, v in os.environ.items() if not k.startswith("UV_")}
    env.update({"UV_NO_CONFIG": "1", "UV_KEYRING_PROVIDER": "disabled", "NETRC": str(work / "absent.netrc"),
                "UV_CACHE_DIR": str(work / "cache")})
    cmd = [uv, "pip", "compile", str(work / "req.in"), "--no-cache", "--no-header", "--python-version", "3.12",
           "--index-url", index.url("private", "/team/private/simple"),
           "--extra-index-url", index.url("team", "/team")]
    r = subprocess.run(cmd, capture_output=True, text=True, env=env, timeout=180)
    resolved = [line.strip() for line in r.stdout.splitlines() if line.strip().startswith("shelfnote==")]
    return {"exit": r.returncode, "resolved": resolved,
            "requests": [{k: e[k] for k in ("path", "user_sent", "status")} for e in index.log]}


def probe():
    out = {}
    index = Index()
    try:
        for layout in LAYOUTS:
            index.files_prefix = layout
            for v in VERSIONS:
                uv = ensure_uv(v)
                index.log.clear()
                with tempfile.TemporaryDirectory() as d:
                    out[f"{v} wheel under {layout}"] = run_uv(uv, index, Path(d))
    finally:
        index.close()
    return out


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    out = probe()
    text = json.dumps(out, indent=2) + "\n"
    if "--write" in argv:
        (HERE / "expected.json").write_text(text, encoding="utf-8")
    sys.stdout.write(text)
    expected = json.loads((HERE / "expected.json").read_text(encoding="utf-8"))
    ok = out == expected
    print("matches expected.json" if ok else "DIFFERS from expected.json")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
