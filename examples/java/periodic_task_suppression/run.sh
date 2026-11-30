#!/usr/bin/env sh
# Author: Sandeep Belgavi. Compile and run the probe, then compare with the recorded JDK 23 output (java.version line excluded).
set -eu
cd "$(dirname "$0")"
rm -rf out && mkdir out
javac -d out src/PeriodicTaskProbe.java
java -cp out PeriodicTaskProbe > out/actual.txt
grep -v '^java.version=' out/actual.txt > out/actual-compare.txt
grep -v '^java.version=' expected-jdk23-windows.txt > out/expected-compare.txt
if diff out/expected-compare.txt out/actual-compare.txt; then echo "output matches expected-jdk23-windows.txt"; else echo "output differs; review before updating"; exit 1; fi
