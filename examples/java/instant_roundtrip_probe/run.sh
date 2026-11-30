#!/bin/sh
# Author: Sandeep Belgavi. Offline checks always; the database probe only when PGJDBC_JAR and PROBE_JDBC_URL are set.
set -e
cd "$(dirname "$0")"
java src/RoundingCheck.java > actual-offline.txt
if diff expected-offline.txt actual-offline.txt; then echo "offline checks match expected-offline.txt"; else exit 1; fi
if [ -n "$PGJDBC_JAR" ] && [ -n "$PROBE_JDBC_URL" ]; then
  java -cp "$PGJDBC_JAR" src/InstantRoundTrip.java "$PROBE_JDBC_URL" > actual-db.txt
  grep -E '^(write|server_literal)' actual-db.txt > actual-db.cmp
  grep -E '^(write|server_literal)' recorded-jdk23-pg18.txt > recorded-db.cmp
  if diff recorded-db.cmp actual-db.cmp; then echo "database round trip matches recorded-jdk23-pg18.txt"; else echo "database round trip differs"; exit 1; fi
fi
rm -f actual-offline.txt actual-db.txt actual-db.cmp recorded-db.cmp
