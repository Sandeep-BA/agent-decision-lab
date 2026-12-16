#!/usr/bin/env bash
# Author: Sandeep Belgavi. Runs every OomProbe mode with and without -XX:+ExitOnOutOfMemoryError and checks
# exit codes and messages against the guide's table. Usage: bash test.sh   (JDK 17+ on PATH; about 30 s)
set -u
cd "$(dirname "$0")"
javac -d . OomProbe.java || exit 1
OPTS="-Xmx64m -XX:MaxDirectMemorySize=16m"
fail=0
run() { # mode, extra-flag -> sets OUT and CODE
  OUT=$(java $OPTS $2 -cp . OomProbe "$1" 2>&1); CODE=$?
}
check() { # name, expected-code, expected-substring
  if [ "$CODE" -eq "$2" ] && printf '%s' "$OUT" | grep -qF -- "$3"; then echo "ok   $1 (exit $CODE)"
  else echo "FAIL $1: exit $CODE, wanted $2 and '$3'"; fail=1; fi
}
for m in heap-thread heap-executor heap-caught; do
  run $m "";                              check "$m default"   0 "still running after OOM"
  run $m "-XX:+ExitOnOutOfMemoryError";   check "$m with flag" 3 "Terminating due to java.lang.OutOfMemoryError: Java heap space"
done
run direct-thread "";                            check "direct-thread default"   0 "Cannot reserve 4194304 bytes of direct buffer memory"
run direct-thread "-XX:+ExitOnOutOfMemoryError"; check "direct-thread with flag (flag does not fire)" 0 "still running after OOM"
run direct-thread-handler "";                    check "direct-thread with uncaught handler" 3 "handler: uncaught in worker"
run heap-thread-handler "";                      check "heap-thread with uncaught handler"   3 "handler: uncaught in worker"
rm -f OomProbe.class
exit $fail
