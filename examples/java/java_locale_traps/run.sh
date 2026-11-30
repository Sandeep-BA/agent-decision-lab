#!/bin/sh
# Author: Sandeep Belgavi. Requires Java 17 or newer on PATH.
set -e
cd "$(dirname "$0")"
java -Dstdout.encoding=UTF-8 src/LocaleTraps.java
java src/LocaleTraps.java --check
