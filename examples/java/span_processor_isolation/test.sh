#!/usr/bin/env bash
# Run all four version/mode pairs and compare stdout and the warning count with expected_output.txt.
# Author: Sandeep Belgavi.
set -euo pipefail
cd "$(dirname "$0")"
./fetch_jars.sh
actual=$(for v in 1.68.0 1.69.0; do for m in start end; do
  out=$(./run.sh "$v" "$m" 2>stderr.tmp)
  warns=$(grep -c '^WARNING: SpanProcessor.on' stderr.tmp || true)
  echo "version=$v $out warnings=$warns"
done; done)
rm -f stderr.tmp
if diff <(echo "$actual") <(tr -d '\r' < expected_output.txt); then echo "PASS: 4 of 4 runs match"; else echo "FAIL" >&2; exit 1; fi
