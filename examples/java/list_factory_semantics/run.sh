#!/usr/bin/env sh
# Author: Sandeep Belgavi. Compile, compare the probe with the recorded JDK 23 output, run the checks.
set -e
cd "$(dirname "$0")"
rm -rf out && mkdir out
javac -d out src/ListProbe.java src/ShelfTest.java
java -cp out ListProbe | grep -v '^java.version=' > out/probe.txt
grep -v '^java.version=' expected-jdk23.txt | diff - out/probe.txt
echo "probe output matches expected-jdk23.txt"
java -cp out ShelfTest
