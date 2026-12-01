# How JVM Heap Defaults Change When Available Memory Gets Small

Author: **Sandeep Belgavi**.

Original teaching example, companion to *How JVM Heap Defaults Change When Available Memory Gets Small* (https://aicassindra.com/blogs/java/jvm_default_heap_sizing_maxram.html).

`HeapSweep.java` runs `java -XX:MaxRAM=<size> -XX:+PrintFlagsFinal -version` for eight sizes and three flag settings, reads `MaxHeapSize`, and compares each value with the rule in HotSpot's `Arguments::set_heap_size` (jdk23u), including the small-machine branch and the 126 MiB default floor.

## Prerequisites

A JDK 11 or newer that can run single-file source programs (recorded with JDK 23.0.2 on Windows 11). No dependencies.

## Commands

From this directory:

```text
java HeapSweep.java
java HeapSweep.java --check   # exits 1 if any cell differs from the rule
```

## Expected output

`expected-jdk23-windows.txt`: 25 percent above 504 MiB, a 126 MiB floor between 252 and 504 MiB, 50 percent below that, and `MaxRAMPercentage=75` ignored on small machines.

## Limitations

`-XX:MaxRAM` stands in for a container limit. On Linux, HotSpot reads the cgroup limit instead (os_linux.cpp); that path was read in the source, not run. Heap alignment is assumed to be 2 MiB, which matched every case measured with G1. All data is synthetic. Views are my own and do not represent any employer, past or present.

## Configuration

The accompanying `.env.example` documents optional settings. Offline tests need no secrets.
