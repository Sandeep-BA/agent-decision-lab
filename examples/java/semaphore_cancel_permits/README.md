# Cancel Async Work Without Returning a Semaphore Permit Twice

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Cancel Async Work Without Returning a Semaphore Permit Twice* (https://aicassindra.com/blogs/java/java_semaphore_cancel_release_twice.html).

`src/SemaphoreCancelProbe.java` holds two permits of a `java.util.concurrent.Semaphore`, cancels 5 waiting and 2 running tasks with `Future.cancel(true)`, then measures available permits and the peak number of concurrent callers among 12 new tasks. Four release patterns: release in a finally that also covers `acquire()`, acquire before try, acquire before try plus a canceller that also releases, and a guarded `Permit` that releases at most once.

## Prerequisites

JDK 17 or newer (javac and java on the PATH) and a POSIX shell. Recorded on JDK 23.0.2. No dependencies.

## Commands

From this directory:

```text
sh run.sh
```

## Expected output

`recorded-jdk23.txt` (compared line by line by `run.sh`): with a limit of 2, the finally-covers-acquire pattern ends with 7 permits and 7 concurrent callers; the double release ends with 9 and 9; acquire-before-try and the guarded permit keep 2 and 2.

## Limitations

Latches make the cancellation points deterministic; real code may be cancelled anywhere. The guarded permit has a small window between `acquire()` returning and the flag being set, documented in the article. All data is synthetic. Views are my own and do not represent any employer, past or present.
