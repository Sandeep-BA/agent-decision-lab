"""Download the Netty jars the probe needs from Maven Central and verify their SHA-1 files.
Author: Sandeep Belgavi. Usage: python get_jars.py 4.2.22.Final   (writes jars/<version>/)"""
import hashlib
import sys
import urllib.request
from pathlib import Path

ARTIFACTS = ["netty-buffer", "netty-codec-base", "netty-codec-compression", "netty-codec-http", "netty-codec-http2",
             "netty-common", "netty-handler", "netty-resolver", "netty-transport"]
BASE = "https://repo1.maven.org/maven2/io/netty/{a}/{v}/{a}-{v}.jar"


def fetch(version: str) -> Path:
    target = Path(__file__).parent / "jars" / version
    target.mkdir(parents=True, exist_ok=True)
    for a in ARTIFACTS:
        url = BASE.format(a=a, v=version)
        data = urllib.request.urlopen(url, timeout=60).read()
        expected = urllib.request.urlopen(url + ".sha1", timeout=60).read().decode().split()[0]
        if hashlib.sha1(data).hexdigest() != expected:
            raise SystemExit(f"checksum mismatch for {url}")
        (target / f"{a}.jar").write_bytes(data)
    return target


if __name__ == "__main__":
    for v in sys.argv[1:] or ["4.2.22.Final"]:
        print(fetch(v))
