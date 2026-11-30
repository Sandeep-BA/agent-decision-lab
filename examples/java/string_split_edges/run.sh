#!/usr/bin/env sh
# Author: Sandeep Belgavi. Compile and run the probes and the parser checks; compare probe output with the recorded JDK 23 output.
set -eu
cd "$(dirname "$0")"
rm -rf out && mkdir out
javac -d out src/SplitProbe.java src/TokProbe.java src/ReturnRecordTest.java
java -cp out SplitProbe > out/actual.txt
java -cp out TokProbe >> out/actual.txt
grep -v '^java.version=' out/actual.txt > out/actual-compare.txt
grep -v '^java.version=' expected-jdk23.txt > out/expected-compare.txt
if diff out/expected-compare.txt out/actual-compare.txt; then echo "output matches expected-jdk23.txt"; else echo "output differs; review before updating"; exit 1; fi
java -cp out ReturnRecordTest
