#!/usr/bin/env bash
# Author: Sandeep Belgavi. Download the four pgjdbc versions from Maven Central and verify their sha1.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p jars
while read -r version sha1; do
  f="jars/postgresql-$version.jar"
  [ -f "$f" ] || curl -fsSL -o "$f" "https://repo1.maven.org/maven2/org/postgresql/postgresql/$version/postgresql-$version.jar"
  got=$(sha1sum "$f" | cut -c1-40)
  [ "$got" = "$sha1" ] || { echo "sha1 mismatch for $f: $got" >&2; exit 1; }
  echo "ok $f"
done <<'LIST'
42.7.14 0e7c94ce80cb1dd9875ff44ffe6a40a8aaa3eefd
42.7.15 b914f940d45e3a661e9faab38b0091f432b65c27
42.5.6 6308e5c6e8fe33898e8f2214251aa8bc153f86b4
42.5.7 cc515075f639ebc996e290fbac814c9ebee1ddd3
LIST
