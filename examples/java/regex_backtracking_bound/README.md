# java.util.regex Has No Timeout: Find Catastrophic Backtracking, Then Bound It

Author: **Sandeep Belgavi**.

Original teaching example for https://aicassindra.com/blogs/java/java_regex_catastrophic_backtracking_bound.html.

`RegexBacktrackingProbe.java` matches patterns through a `CharSequence` that counts every character read and throws after a budget. The count is deterministic for a JDK build, so it shows growth without timing noise: a top-level greedy loop that JDK 23 memoizes, the shapes the memoization skips (a bounded maximum, a nested loop, a back-reference), possessive and flattened rewrites, `find()` against `matches()`, and a budget that stops a runaway match.

## Prerequisites

JDK 17 or newer (recorded with JDK 23.0.2 on Windows 11). No dependencies.

## Commands

From this directory:

```text
sh run.sh
```

## Expected output

`expected-jdk23-windows.txt` is the recorded output. `run.sh` compares a fresh run with it, ignoring the elapsed-time line.

## Limitations

Character reads approximate work; they are not CPU time. Other JDK versions can memoize different shapes, so rerun the probe on the JDK you deploy. All data is synthetic. Views are my own and do not represent any employer, past or present.
