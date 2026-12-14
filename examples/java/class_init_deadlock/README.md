# class_init_deadlock

**Author: Sandeep Belgavi**

Companion to the guide *Class Initialization Deadlocks in Java: Two Threads, Two Classes and No Lock in the Dump* on aicassindra.com
(https://aicassindra.com/blogs/java/java_class_initialization_deadlock.html) and to the lab *Class initialization deadlock: two threads, two initializers*
(https://aicassindra.com/labs/threading/class_init_deadlock_interleaving.html).

`ClassInitProbe.java` reproduces the interface and implementation initialization cycle described in Micronaut core pull request 14693, with synthetic help-desk names. An interface `CaseFields` has a default method and a constant `EMPTY` that is an instance of its implementation `CaseFieldsMap`. By the Java Language Specification (12.4.2), initializing `CaseFieldsMap` first initializes superinterfaces that declare a default method, so the two classes need each other. A small latch makes the racy interleaving happen on every run.

Modes:

- `cycle`: thread case-intake reads `CaseFields.EMPTY` while thread case-router builds a `CaseFieldsMap`. Add `dump` to print the relevant `jcmd Thread.print` lines.
- `holder`: the fix used in the pull request. `EMPTY` is an anonymous `CaseFields`, and the map's empty instance lives in a lazy holder class.
- `single`: one thread, same kind of cycle; the implementation's static initializer reads an interface constant that is still null.

Files: ClassInitProbe.java, test.sh, recorded_output.txt, .env.example.

## Prerequisites

JDK 21 or newer (the probe uses `Thread.threadId()` and the single-file source launcher); `jcmd` on `PATH` for the dump mode. Recorded with JDK 23.0.2 on Windows 11. No dependencies, no build tool, no network.

## Run

```
java ClassInitProbe.java cycle dump
java ClassInitProbe.java holder
java ClassInitProbe.java single
bash test.sh
```

The cycle mode waits three seconds, reports, and exits with `System.exit`, so it does not hang your terminal.

## Expected results

From `recorded_output.txt` (thread ids and addresses normalized):

- cycle: `both threads finished: false`; `ThreadMXBean.findDeadlockedThreads: null (none reported)`; both threads `RUNNABLE` with `lock=null`; the dump shows each thread `in Object.wait()` and `waiting on the Class initialization monitor for` the other class.
- holder: both threads finish.
- single: `DefaultsImpl saw Defaults.SECOND as: null`.

## Tests

`test.sh` runs all three modes and checks seven expected lines: the hang, the empty deadlock report, both thread states, the holder fix, the null constant and, when `jcmd` is available, the class initialization monitor in the dump.

## Limitations

- The latch forces the interleaving; without it the hang depends on timing and is rare, which is the point of the guide.
- Thread dump wording comes from one JDK (23.0.2); other versions may phrase it differently.
- The classes are synthetic stand-ins for the Micronaut types; this is not Micronaut code.
