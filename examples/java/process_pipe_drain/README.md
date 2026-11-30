# A Java Process That Never Exits: Undrained Output Pipes Block the Child, and How to Read, Redirect or Discard

Author: **Sandeep Belgavi**.

Original teaching example, companion to *A Java Process That Never Exits: Undrained Output Pipes Block the Child, and How to Read, Redirect or Discard* (https://aicassindra.com/blogs/java/java_process_pipe_deadlock.html).

`src/PipeProbe.java` starts itself as a child process that writes a chosen number of bytes to standard output and standard error, then handles the child's output in six ways: wait first and read later (the anti-pattern, with a binary search for the size at which it blocks), read standard output then standard error, drain both concurrently, merge with `redirectErrorStream`, redirect to `DISCARD`, and redirect to a file. `run.sh` compiles it with `--release 17`, runs it and compares the output with the recording for your operating system.

## Prerequisites

JDK 17 or newer (javac and java on the PATH) and a POSIX shell. The recording was made on JDK 23.0.2 on Windows 11 (Git Bash). No dependencies.

## Commands

From this directory:

```text
sh run.sh
```

## Expected output

`recorded-jdk23-windows.txt`: waiting before reading lets a child exit with 4,096 bytes of output and blocks it at 4,608 bytes; with 1,000,000 bytes per stream, waiting first and reading standard output before standard error both leave the child blocked until it is destroyed after 4 seconds, while concurrent draining, merging, discarding and redirecting to a file all exit 0 with every byte accounted for.

## Limitations

One recording on one machine. The threshold depends on the platform pipe size (the JDK on Windows uses 4096+24 bytes; Linux pipes default to 65,536 bytes) and on write sizes, so it is an illustration, not a constant. On other systems `run.sh` prints your results to `actual.txt` when no recording exists. All data is synthetic. Views are my own and do not represent any employer, past or present.
