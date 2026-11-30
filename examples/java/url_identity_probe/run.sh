#!/bin/sh
# Author: Sandeep Belgavi. Compile, run with the counting resolver on the class path, compare with the recording.
set -e
cd "$(dirname "$0")"
rm -rf out && mkdir -p out/META-INF/services
javac -Xlint:all -d out src/*.java
cp src/META-INF/services/java.net.spi.InetAddressResolverProvider out/META-INF/services/
java -cp out UrlProbe > actual.txt
grep -v '^java.version=' actual.txt > actual.cmp
grep -v '^java.version=' expected-jdk23.txt > expected.cmp
if diff expected.cmp actual.cmp; then echo "matches expected-jdk23.txt"; else echo "differs from expected-jdk23.txt"; exit 1; fi
