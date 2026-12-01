#!/bin/sh
# Author: Sandeep Belgavi. Compiles the probe with every javac lint enabled (it reports no warning for any of these
# pitfalls), runs it, and compares every line after the first (the JDK version) with recorded-jdk23.txt.
set -e
cd "$(dirname "$0")"
rm -rf out
javac -Xlint:all --release 17 -d out src/BoxingProbe.java
java -cp out BoxingProbe | tr -d '\r' > actual.txt
head -1 actual.txt
tail -n +2 recorded-jdk23.txt > recorded.cmp
tail -n +2 actual.txt > actual.cmp
if diff recorded.cmp actual.cmp; then echo "output matches recorded-jdk23.txt"; else exit 1; fi
rm -rf out actual.txt actual.cmp recorded.cmp
