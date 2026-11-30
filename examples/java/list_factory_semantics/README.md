# Arrays.asList Returns a Fixed-Size View: add Throws, set Writes Through and List.of Rejects Null

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Arrays.asList Returns a Fixed-Size View: add Throws, set Writes Through and List.of Rejects Null* (https://aicassindra.com/blogs/java/java_arrays_aslist_fixed_size_view.html).

`src/ListProbe.java` prints what `Arrays.asList`, `List.of`, `List.copyOf`, `Collections.unmodifiableList`, `Stream.toList` and `Collectors.toList` allow (add, remove, set, sort, null) and which ones are views. `src/ShelfTest.java` holds the guide's `Shelf` value class and the legacy helper, with eight checks.

## Prerequisites

JDK 17 or newer (`Stream.toList`); recorded with JDK 23.0.2 on Windows 11. A POSIX shell for `run.sh`.

## Commands

From this directory:

```text
sh run.sh
```

## Expected output

`expected-jdk23.txt`; `run.sh` compares the probe output with it (the java.version line excluded) and then runs the checks, which print `all checks passed`.

## Limitations

One JDK version recorded. Most behaviour is specified in the Javadoc; the `Collectors.toList` mutability and the `removeIf` behaviour on fixed-size lists are what this JDK does, not guarantees. All data is synthetic. Views are my own and do not represent any employer, past or present.
