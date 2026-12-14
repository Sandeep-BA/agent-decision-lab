#!/usr/bin/env bash
# Author: Sandeep Belgavi. Checks the three probe modes against the expected behaviour.
# Usage: bash test.sh   (needs JDK 17+ on PATH; runs the single-file source launcher)
set -u
cd "$(dirname "$0")"
fail=0
check() { # name, output, expected substring
  if printf '%s' "$2" | grep -qF -- "$3"; then echo "ok   $1"; else echo "FAIL $1: missing '$3'"; fail=1; fi
}
out=$(java ClassInitProbe.java cycle 2>&1)
check "cycle hangs"                         "$out" "both threads finished: false"
check "no deadlock reported by JMX"         "$out" "findDeadlockedThreads: null (none reported)"
check "intake shows RUNNABLE without lock"  "$out" "case-intake: state=RUNNABLE lock=null"
check "router shows RUNNABLE without lock"  "$out" "case-router: state=RUNNABLE lock=null"
out=$(java ClassInitProbe.java holder 2>&1)
check "holder fix finishes"                 "$out" "both threads finished: true"
out=$(java ClassInitProbe.java single 2>&1)
check "single thread sees null constant"    "$out" "DefaultsImpl saw Defaults.SECOND as: null"
if command -v jcmd >/dev/null 2>&1; then
  out=$(java ClassInitProbe.java cycle dump 2>&1)
  check "dump names the init monitor"       "$out" "waiting on the Class initialization monitor for ClassInitProbe\$CaseFields"
else
  echo "skip dump check: jcmd not on PATH"
fi
exit $fail
