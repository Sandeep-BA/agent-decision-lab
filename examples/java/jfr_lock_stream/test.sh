#!/usr/bin/env bash
# Author: Sandeep Belgavi. Checks the stable parts of the JFR stream behaviour (not the timings).
# Usage: bash test.sh   (JDK 17+ on PATH; single-file source launcher)
set -u
cd "$(dirname "$0")"
fail=0
check() { # name, output, expected substring
  if printf '%s' "$2" | grep -qF -- "$3"; then echo "ok   $1"; else echo "FAIL $1: missing '$3'"; fail=1; fi
}
out=$(java JfrLockStream.java 2>&1)
check "only the long hold is recorded at 20 ms" "$out" "short holds=2 contended events=1"
check "waiting thread named"                    "$out" "monitor-enter thread=case-waiter-120"
check "previous owner named"                    "$out" "previousOwner=case-holder"
check "GC event streamed"                       "$out" "cause=System.gc()"
check "misspelled name accepted, never fires"   "$out" "misspelled-name events=0"
check "delivered within 5 s"                    "$out" "first event within 5 s=true"
wait_ms=$(printf '%s' "$out" | sed -n 's/.*waited=\([0-9]*\) ms.*/\1/p' | head -1)
if [ -n "$wait_ms" ] && [ "$wait_ms" -ge 100 ] && [ "$wait_ms" -le 140 ]; then echo "ok   recorded wait ${wait_ms} ms is near the 120 ms hold"; else echo "FAIL recorded wait '${wait_ms}'"; fail=1; fi
exit $fail
