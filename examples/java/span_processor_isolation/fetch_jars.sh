#!/usr/bin/env bash
# Download the pinned OpenTelemetry Java jars from Maven Central and check each against jars.sha1.
# Author: Sandeep Belgavi.
set -euo pipefail
cd "$(dirname "$0")"
for v in 1.68.0 1.69.0; do
  mkdir -p "lib$v"
  for a in opentelemetry-api opentelemetry-common opentelemetry-context opentelemetry-sdk-common opentelemetry-sdk-trace; do
    jar="$a-$v.jar"
    [ -f "lib$v/$jar" ] || curl -fsSL -o "lib$v/$jar" "https://repo1.maven.org/maven2/io/opentelemetry/$a/$v/$jar"
    want=$(grep " $jar\$" jars.sha1 | cut -d' ' -f1)
    got=$(sha1sum "lib$v/$jar" | cut -d' ' -f1)
    [ "$want" = "$got" ] || { echo "sha1 mismatch for $jar" >&2; exit 1; }
  done
done
echo "jars ok"
