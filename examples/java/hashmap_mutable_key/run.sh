#!/bin/sh
# Author: Sandeep Belgavi. Compiles the probe, runs it and compares the output (except the
# java.version and os lines) with the JDK 23 recording. HashMap, HashSet and TreeMap behaviour
# does not depend on the operating system.
set -e
cd "$(dirname "$0")"
rm -rf out
javac --release 17 -d out src/MutableKeyProbe.java
java -cp out MutableKeyProbe | grep -v '^java.version\|^os ' > actual.txt
grep -v '^java.version\|^os ' recorded-jdk23.txt > recorded.cmp
if diff recorded.cmp actual.txt; then echo "output matches recorded-jdk23.txt"; else exit 1; fi
rm -rf actual.txt recorded.cmp out
