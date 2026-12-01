# Copy Then Clear Loses a Concurrent Write: ADK Java Moves Pending State Deltas Entry by Entry

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Copy Then Clear Loses a Concurrent Write: ADK Java Moves Pending State Deltas Entry by Entry* (https://aicassindra.com/blogs/adk_java/adk_java_pending_delta_concurrent_write.html).

`src/ConcurrentMapDrainProbe.java` drains a `ConcurrentHashMap` of pending state writes into an event twice, as an agent runner does between events, using "copy everything, then clear" and "copy each entry, then remove(key, copiedValue)", the shape of google/adk-java commit fca65ef (16 November 2026). A hook in a map subclass makes another writer act exactly once between the copy and the cleanup, the technique the upstream regression test uses.

## Prerequisites

JDK 17 or newer and a POSIX shell. Recorded on JDK 23.0.2. No dependencies.

## Commands

From this directory:

```text
sh run.sh
```

## Expected output

`recorded-jdk23.txt` (compared by `run.sh`). Copy-then-clear stores `attempt=1` and loses the newer `attempt=2` and a new key `approver`. Moving entries keeps the newer value pending and delivers it in the next event (stored `attempt=2`), and delivers the new key in the next event. A write equal to the copied value is removed with it, which is harmless for last-value state.

## Limitations

A deterministic hook, not a timing race; it shows the interleaving, not how often it happens. Not ADK code: a standalone illustration of the pattern. All data is synthetic. Views are my own and do not represent any employer, past or present.
