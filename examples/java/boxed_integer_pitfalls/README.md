# Boxed Integers Compare Equal Only Up to 127: ==, Long Map Keys and List.remove(int)

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Boxed Integers Compare Equal Only Up to 127: ==, Long Map Keys and List.remove(int)* (https://aicassindra.com/blogs/java/java_boxed_integer_equality_cache.html).

`src/BoxingProbe.java` prints one line per check: `==` on boxed Integer and Long values around the cache range, a `Map<Long, V>` looked up with an `int`, `List<Integer>.remove(int)` versus `remove(Object)`, unboxing null (including in a ternary) and a comparator-style `==`. `run.sh` compiles it with `-Xlint:all` (no warnings) and compares the output with `recorded-jdk23.txt`.

## Prerequisites

A JDK 17 or newer on PATH (javac and java). Recorded on JDK 23.0.2. A POSIX shell for run.sh.

## Commands

From this directory:

```text
sh run.sh
javac -d out src/BoxingProbe.java && java -XX:AutoBoxCacheMax=2000 -cp out BoxingProbe   # compare with recorded-jdk23-autoboxcachemax-2000.txt
```

## Expected output

`recorded-jdk23.txt`: 127 is == and 128 is not, for Integer and Long; the int lookup in a Map of Long returns null; remove(1) on [1, 5, 3] gives [1, 3]; remove(3) throws IndexOutOfBoundsException; both unboxing cases throw NullPointerException. With -XX:AutoBoxCacheMax=2000, Integer 128 and 1000 compare == while Long 128 still does not.

## Limitations

Cache behaviour above 127 is a HotSpot implementation detail; the recording documents JDK 23.0.2 only. All data is synthetic. Views are my own and do not represent any employer, past or present.
