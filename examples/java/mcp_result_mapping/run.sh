#!/bin/sh
# Author: Sandeep Belgavi. Runs the probe and compares its output with the recording.
set -e
cd "$(dirname "$0")"
mvn -q -B compile exec:java 2>/dev/null | grep -v SLF4J > actual.txt
if diff recorded-adk-1.14.0.txt actual.txt; then echo "output matches recorded-adk-1.14.0.txt"; else exit 1; fi
rm -f actual.txt
