#!/bin/sh
# Author: Sandeep Belgavi. Compiles the probe, runs it, and compares every line after the first (the JDK version)
# with recorded-jdk23.txt. The hook makes the concurrent write happen once, at a fixed point, so the output is deterministic.
set -e
cd "$(dirname "$0")"
rm -rf out
javac --release 17 -d out src/ConcurrentMapDrainProbe.java
java -cp out ConcurrentMapDrainProbe | tr -d '\r' > actual.txt
head -1 actual.txt
tail -n +2 recorded-jdk23.txt > recorded.cmp
tail -n +2 actual.txt > actual.cmp
if diff recorded.cmp actual.cmp; then echo "output matches recorded-jdk23.txt"; else exit 1; fi
rm -rf out actual.txt actual.cmp recorded.cmp
