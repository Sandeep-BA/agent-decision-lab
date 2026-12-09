"""Download the pgjdbc driver from Maven Central and verify its SHA-1 file. Author: Sandeep Belgavi.
Usage: python get_jar.py [version]   (default 42.7.15; writes jars/postgresql-<version>.jar)"""
import hashlib
import sys
import urllib.request
from pathlib import Path

URL = "https://repo1.maven.org/maven2/org/postgresql/postgresql/{v}/postgresql-{v}.jar"

if __name__ == "__main__":
    v = sys.argv[1] if len(sys.argv) > 1 else "42.7.15"
    data = urllib.request.urlopen(URL.format(v=v), timeout=60).read()
    expected = urllib.request.urlopen(URL.format(v=v) + ".sha1", timeout=60).read().decode().split()[0]
    if hashlib.sha1(data).hexdigest() != expected:
        raise SystemExit("checksum mismatch")
    target = Path(__file__).parent / "jars" / f"postgresql-{v}.jar"
    target.parent.mkdir(exist_ok=True)
    target.write_bytes(data)
    print(target)
