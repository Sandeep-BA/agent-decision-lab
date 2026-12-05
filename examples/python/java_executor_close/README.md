# ExecutorService.close() Waits for Every Task, So Try-With-Resources Can Hang

Author: **Sandeep Belgavi**.

Companion article: https://aicassindra.com/blogs/java/java_executor_service_close_waits.html

Two Java probe programs that check the documented behaviour of `ExecutorService.close()` and of scheduled executors at shutdown, and a Python harness that compiles, runs and checks them.

## Prerequisites

JDK 21 or later (`javac` and `java` on PATH) for the live run; Python 3.11 or later for the harness and tests. Standard library only.

## Commands

```text
python run_probe.py
python -m unittest discover -v
```

The `.env.example` file is a template only and is not loaded automatically. No credentials are required.

## Fixtures and expected output

`recorded-output.txt` is the output from JDK 23.0.2 on December 5, 2026. The tests check the recorded values against ranges derived from the specified behaviour (for example, closing a pool with an 800 ms task returns after at least 800 ms; an interrupt does not shorten close for a task that ignores interrupts). When `javac` is available, a further test compiles and runs the probes and applies the same checks to the live output.

## Limitations

Timings are single runs on one machine and only confirm documented behaviour; they are not benchmarks. Thread scheduling can widen the ranges on a loaded machine.

Views are my own and do not represent any employer, past or present.
