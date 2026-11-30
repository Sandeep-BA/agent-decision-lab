#!/bin/sh
# Author: Sandeep Belgavi. Compiles both probes. FilesHandleProbe output (except the first line) is compared with the
# JDK 23 recording. HandleCountProbe asks PowerShell for this process's handle count, so it runs on Windows only;
# its counts vary run to run, so it checks the pattern (one handle per referenced unclosed stream) instead.
set -e
cd "$(dirname "$0")"
rm -rf out
javac --release 17 -Xlint:-unchecked -d out src/FilesHandleProbe.java src/HandleCountProbe.java
java -cp out FilesHandleProbe | tr -d '\r' | tail -n +2 > actual.txt
sed -n '2,/^---$/p' recorded-jdk23-windows11.txt | grep -v '^---$' > recorded.cmp
if diff recorded.cmp actual.txt; then echo "FilesHandleProbe output matches recorded-jdk23-windows11.txt"; else exit 1; fi
case "$(uname -s)" in
  MINGW*|MSYS*|CYGWIN*) java -cp out HandleCountProbe 2000 ;;
  *) echo "HandleCountProbe skipped: it reads the Windows handle count" ;;
esac
rm -rf actual.txt recorded.cmp out
