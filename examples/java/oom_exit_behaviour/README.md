# oom_exit_behaviour

**Author: Sandeep Belgavi**

Companion to the guide *Java OutOfMemoryError Kills a Thread, Not the JVM: ExitOnOutOfMemoryError Measured* on
aicassindra.com (https://aicassindra.com/blogs/java/java_outofmemoryerror_exit_on_oom.html).

`OomProbe.java` fills the heap or direct buffer memory in one of four shapes and reports from the main thread:

- `heap-thread`: a plain worker thread runs out of heap;
- `heap-executor`: a task in an `ExecutorService` runs out of heap;
- `heap-caught`: the code catches the `OutOfMemoryError` itself;
- `direct-thread`: a worker thread hits the `-XX:MaxDirectMemorySize` limit with `ByteBuffer.allocateDirect`.

Adding `-handler` to a mode installs a default uncaught exception handler that calls `Runtime.halt(3)` on any
`VirtualMachineError`, as printed in the guide.

Files: OomProbe.java, test.sh, recorded_output.txt, .env.example.

## Prerequisites

JDK 17 or newer on `PATH` (`javac` and `java`); recorded with JDK 23.0.2 on Windows 11 under Git Bash. No
third-party libraries, so there are no dependencies to pin. Each run uses at most 64 MiB of heap and 16 MiB of
direct memory.

## Run

```
javac -d . OomProbe.java
java -Xmx64m -XX:MaxDirectMemorySize=16m -cp . OomProbe heap-thread
java -Xmx64m -XX:MaxDirectMemorySize=16m -XX:+ExitOnOutOfMemoryError -cp . OomProbe heap-thread
java -Xmx64m -XX:MaxDirectMemorySize=16m -XX:+ExitOnOutOfMemoryError -cp . OomProbe direct-thread
java -Xmx64m -XX:MaxDirectMemorySize=16m -cp . OomProbe direct-thread-handler
bash test.sh
```

## Expected results

| Mode | Default JVM | With -XX:+ExitOnOutOfMemoryError |
| --- | --- | --- |
| heap-thread | thread ends, main continues, exit 0 | exit 3, `Terminating due to java.lang.OutOfMemoryError: Java heap space` |
| heap-executor | error stored in the Future, pool still accepts work, exit 0 | exit 3 |
| heap-caught | caught, main continues, exit 0 | exit 3, the catch never runs |
| direct-thread | thread ends, main continues, exit 0 | thread ends, main continues, exit 0 |
| direct-thread-handler | exit 3 from the handler | not run |
| heap-thread-handler | exit 3 from the handler | not run |

`recorded_output.txt` holds the full output of every run.

## Tests

`test.sh` runs the ten cases above and checks each exit code and message. All ten passed on JDK 23.0.2.

## Limitations

- One JDK (23.0.2, HotSpot) on one operating system. The flags are HotSpot options; other JVMs may differ.
- Metaspace, native thread creation and `CrashOnOutOfMemoryError` were not tested.
- The direct-buffer result is the behaviour of this JDK. Re-run `test.sh` on the JDK you deploy before relying on it.
