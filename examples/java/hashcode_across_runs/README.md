# Java hashCode Is Not Stable Across Runs: Enum and Identity Hashes Change Between JVMs, So Never Partition or Persist by Them

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Java hashCode Is Not Stable Across Runs: Enum and Identity Hashes Change Between JVMs, So Never Partition or Persist by Them* (https://aicassindra.com/blogs/java/java_hashcode_not_stable_across_runs.html).

`src/ShelfPartition.java` decides which of 8 partitions an order for the HISTORY shelf of Belgavi's Book Store goes to, three ways: by the enum's `hashCode()` (an identity hash), by `name().hashCode()` (`String.hashCode` is specified), and by CRC32 of a text key. `run.sh` compiles it and runs it seven times: twice identically, after one and after five unrelated identity hashes, with the key computed on a new thread, with class data sharing off and in interpreter-only mode. It does not compare values with the recording, because identity hashes differ between JDK builds and machines; it checks that the two identical runs agree, that the enum-hash partition moves under at least one condition, and that the name and CRC32 partitions never move.

## Prerequisites

JDK 17 or newer (`javac` and `java` on the PATH) and a POSIX shell. No dependencies. The recording was made on JDK 23.0.2 on Windows 11 (Git Bash).

## Commands

From this directory:

```text
sh run.sh
```

## Expected output

`recorded-jdk23.txt`: two identical runs print the same enum hash (1160460865, partition 1), and so does `-Xint`. One earlier identity hash moves it to partition 5, five earlier ones to partition 3, `-Xshare:off` to partition 3. Computed on a new thread, the hash also changed between two runs of the same command (1075387855 and then 71167697 in the recording session). The name-based partition stays 4 and the CRC32 partition stays 0 in every run.

## Limitations

HotSpot's identity hash generator is an implementation detail and can change between releases; the exact values here are one machine's. The point is the contract: `Object.hashCode` need not be the same from one execution of an application to another. All data is synthetic. Views are my own and do not represent any employer, past or present.
