# A Periodic Java Task Stops Forever After One Exception: ScheduledExecutorService

Author: **Sandeep Belgavi**.

Original teaching example, companion to *A Periodic Java Task Stops Forever After One Exception: ScheduledExecutorService* (https://aicassindra.com/blogs/java/scheduled_executor_periodic_task_silent_stop.html).

`src/PeriodicTaskProbe.java` schedules a synthetic stock-sync task that throws on its third run, with `scheduleAtFixedRate` and `scheduleWithFixedDelay`, and shows that later runs are suppressed and nothing reaches the default uncaught-exception handler. It then shows three defences: a catching wrapper, checking the returned future, and a heartbeat read by a separate checker.

## Prerequisites

JDK 17 or newer (recorded with JDK 23.0.2 on Windows 11). No dependencies. `.env.example` documents that no settings are needed.

## Commands

From this directory:

```text
sh run.sh
```

## Expected output

`expected-jdk23-windows.txt` is the recorded output. `run.sh` compiles, runs and compares, ignoring the java.version line.

## Limitations

Timing-based: the probe observes for 600 ms with a 50 ms period, so a very slow machine could change the heartbeat line. Errors such as OutOfMemoryError deliberately escape the catching wrapper. All data is synthetic. Views are my own and do not represent any employer, past or present.
