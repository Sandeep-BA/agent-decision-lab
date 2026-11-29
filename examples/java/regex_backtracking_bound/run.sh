#!/usr/bin/env sh
# Author: Sandeep Belgavi. Compile and run the probe, then compare with the recorded JDK 23 output (elapsed time excluded).
set -eu
cd "$(dirname "$0")"
rm -rf out && mkdir out
javac -d out src/RegexBacktrackingProbe.java
java -cp out RegexBacktrackingProbe > out/actual.txt
grep -v '^elapsed_ms_varies=' out/actual.txt > out/actual-counts.txt
grep -v '^elapsed_ms_varies=' expected-jdk23-windows.txt | grep -v '^java.version=' > out/expected-counts.txt
grep -v '^java.version=' out/actual-counts.txt > out/actual-compare.txt
if diff out/expected-counts.txt out/actual-compare.txt; then echo "counts match expected-jdk23-windows.txt"; else echo "counts differ (expected on another JDK build; review before updating)"; exit 1; fi
