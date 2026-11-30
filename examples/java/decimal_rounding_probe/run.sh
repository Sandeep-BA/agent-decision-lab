#!/bin/sh
# Author: Sandeep Belgavi. Runs the probe and compares every line except java.version with the recording.
set -e
cd "$(dirname "$0")"
java src/RoundingProbe.java | grep -v '^java.version' > actual.txt
grep -v '^java.version' recorded-jdk23.txt > recorded.cmp
if diff recorded.cmp actual.txt; then echo "output matches recorded-jdk23.txt"; else exit 1; fi
rm -f actual.txt recorded.cmp
