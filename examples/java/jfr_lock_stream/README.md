# jfr_lock_stream

**Author: Sandeep Belgavi**

Companion to the guide *Streaming JFR Lock Contention Events From a Running JVM With RecordingStream* on aicassindra.com
(https://aicassindra.com/blogs/java/jfr_event_streaming_recordingstream.html).

`JfrLockStream.java` opens a `jdk.jfr.consumer.RecordingStream` in its own JVM (JEP 349). It enables `jdk.JavaMonitorEnter` with a threshold and stack traces, and enables `jdk.GarbageCollection`. It then creates three contention episodes on one lock: a holder thread sleeps inside `synchronized` for 5 ms, 5 ms and 120 ms while a waiter tries to enter. It calls `System.gc()` and prints each streamed event, how many milliseconds after the event ended it was delivered, and the event's `monitorClass` and `previousOwner`. It also enables a misspelled event name, `jdk.JavaMonitorEnterr`, to show that JFR accepts the name without an error and never fires it.

Files: JfrLockStream.java, test.sh, recorded_output.txt, .env.example.

## Prerequisites

JDK 17 or newer (JFR streaming arrived in JDK 14); recorded with JDK 23.0.2 on Windows 11. No dependencies, no build tool, no network.

## Run

```
java JfrLockStream.java        # threshold 20 ms
java JfrLockStream.java 1      # threshold 1 ms
bash test.sh
```

## Expected results

From `recorded_output.txt` (two runs at 20 ms, one at 1 ms):

- At 20 ms: `short holds=2 contended events=1`, so only the 120 ms episode is recorded. The waiter's recorded wait is 119 ms, `monitorClass=java.lang.Object`, `previousOwner=case-holder`, and the top frame is the waiting lambda.
- One `G1Full` GC event with cause `System.gc()`.
- Delivery 295 to 351 ms after each event ended in these runs. The guide's two earlier runs measured 247 to 324 ms.
- `misspelled-name events=0`.
- At 1 ms: 2 contended events. Whether a 5 ms episode produces contention at all depends on thread start timing.

## Tests

`test.sh` checks the stable lines: one event at 20 ms, the waiting and previous-owner threads, the GC event, the silent misspelled name, delivery within 5 s, and a recorded wait between 100 and 140 ms. It does not check delivery delays, which vary with the machine and load.

## Limitations

- One JVM on one machine. Delivery delay depends on the recorder's flush cadence, load and JDK version.
- `jdk.JavaMonitorEnter` covers `synchronized` only. `java.util.concurrent` locks appear as `jdk.ThreadPark`.
- The stream here enables only what it uses; a `new RecordingStream()` without a configuration enables nothing by default.
