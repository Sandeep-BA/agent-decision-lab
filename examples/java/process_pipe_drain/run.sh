#!/bin/sh
# Author: Sandeep Belgavi. Compiles the probe, runs every experiment and compares the output
# (except the java.version line) with the recording for this operating system.
set -e
cd "$(dirname "$0")"
rm -rf out
javac --release 17 -d out src/PipeProbe.java
java -cp out PipeProbe | grep -v '^java.version' > actual.txt
case "$(head -n 1 actual.txt)" in
  "os | Windows") REC=recorded-jdk23-windows.txt ;;
  *) REC=recorded-jdk23-linux.txt ;;
esac
if [ ! -f "$REC" ]; then echo "no recording for this OS; output is in actual.txt"; exit 0; fi
grep -v '^java.version' "$REC" > recorded.cmp
if diff recorded.cmp actual.txt; then echo "output matches $REC"; else exit 1; fi
rm -rf actual.txt recorded.cmp out
