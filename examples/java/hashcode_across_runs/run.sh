#!/bin/sh
# Author: Sandeep Belgavi. Compiles ShelfPartition and runs it under seven conditions.
# Identity hash values differ between JDK builds and machines, so this script does not compare
# values with the recording. It checks the properties the article relies on:
#   1. two identical runs print the same enum hash (HotSpot is deterministic for one execution path),
#   2. at least one condition moves the enum-hash partition,
#   3. the name- and CRC32-based partitions never move.
set -e
cd "$(dirname "$0")"
rm -rf out && javac --release 17 -d out src/ShelfPartition.java
run() { printf '%-28s ' "$1"; shift; java "$@" -cp out ShelfPartition $ARGS; }
{
ARGS="0"        run "identical run 1"
ARGS="0"        run "identical run 2"
ARGS="1"        run "one earlier identity hash"
ARGS="5"        run "five earlier identity hashes"
ARGS="0 thread" run "computed on a new thread"
ARGS="0"        run "class data sharing off" -Xshare:off
ARGS="0"        run "interpreter only" -Xint
} | tee actual.txt
r1=$(sed -n 1p actual.txt | cut -c30-); r2=$(sed -n 2p actual.txt | cut -c30-)
[ "$r1" = "$r2" ] || { echo "FAIL: identical runs differ"; exit 1; }
moved=$(sed 's/.*partitionByEnumHash=\([0-9]*\).*/\1/' actual.txt | sort -u | wc -l)
[ "$moved" -gt 1 ] || { echo "FAIL: enum-hash partition never moved"; exit 1; }
[ "$(sed 's/.*partitionByName=\([0-9]*\).*/\1/' actual.txt | sort -u | wc -l)" -eq 1 ] || { echo "FAIL: name partition moved"; exit 1; }
[ "$(sed 's/.*partitionByCrc32=\([0-9]*\).*/\1/' actual.txt | sort -u | wc -l)" -eq 1 ] || { echo "FAIL: CRC32 partition moved"; exit 1; }
echo "checks passed: identical runs agree, the enum-hash partition took $moved values, name and CRC32 partitions did not move"
rm -rf out actual.txt
