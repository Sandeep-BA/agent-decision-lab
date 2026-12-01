#!/bin/sh
# Author: Sandeep Belgavi. Compiles the probe, runs it, and compares every line after the first (the JDK version)
# with recorded-jdk23.txt. The counts are deterministic: latches decide which tasks wait and which hold permits.
set -e
cd "$(dirname "$0")"
rm -rf out
javac --release 17 -d out src/SemaphoreCancelProbe.java
java -cp out SemaphoreCancelProbe | tr -d '\r' > actual.txt
head -1 actual.txt
tail -n +2 recorded-jdk23.txt > recorded.cmp
tail -n +2 actual.txt > actual.cmp
if diff recorded.cmp actual.cmp; then echo "output matches recorded-jdk23.txt"; else exit 1; fi
rm -rf out actual.txt actual.cmp recorded.cmp
