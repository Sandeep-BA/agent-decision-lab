#!/bin/sh
# Author: Sandeep Belgavi. Runs the probe in three JDK configurations and compares the output
# (except the java.version line) with recorded-jdk23.txt. Parser diagnostics on stderr are discarded.
set -e
cd "$(dirname "$0")"
STRICT="${JAVA_HOME:-$(dirname "$(dirname "$(command -v java)")")}/conf/jaxp-strict.properties.template"
{
  java src/XxeProbe.java 2>/dev/null
  java -Djdk.xml.dtd.support=deny src/XxeProbe.java 2>/dev/null
  if [ -f "$STRICT" ]; then java "-Djava.xml.config.file=$STRICT" src/XxeProbe.java 2>/dev/null; else echo "settings | jaxp-strict template not found (JDK 22 or older)"; fi
} | grep -v '^java.version' > actual.txt
grep -v '^java.version' recorded-jdk23.txt > recorded.cmp
if diff recorded.cmp actual.txt; then echo "output matches recorded-jdk23.txt"; else exit 1; fi
rm -f actual.txt recorded.cmp
