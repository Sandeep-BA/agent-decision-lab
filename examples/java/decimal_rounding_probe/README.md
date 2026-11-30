# Java DecimalFormat Shows 4.125 as 4.12: HALF_EVEN by Default and Doubles That Are Not What They Print

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Java DecimalFormat Shows 4.125 as 4.12: HALF_EVEN by Default and Doubles That Are Not What They Print* (https://aicassindra.com/blogs/java/java_decimalformat_half_even_rounding.html).

`src/RoundingProbe.java` formats eight doubles to two decimals five ways (DecimalFormat default, DecimalFormat HALF_UP, `String.format("%.2f")`, `BigDecimal.valueOf(x)` with HALF_UP and `Math.round(x * 100) / 100.0`), prints the exact binary value of each, then rounds decimal values with BigDecimal. Every formatter uses Locale.ROOT, so the output does not depend on the machine.

## Prerequisites

JDK 17 or newer. No dependencies; single-file source launch.

## Commands

From this directory:

```text
java src/RoundingProbe.java
sh run.sh   # runs the probe and compares with recorded-jdk23.txt
```

## Expected output

`recorded-jdk23.txt` (JDK 23.0.2): DecimalFormat defaults to HALF_EVEN, so 4.125 prints 4.12; 4.135, 1.005 and 2.675 are below their ties in binary, so DecimalFormat rounds them down in every half mode while `%.2f` rounds them up; `Math.round` gives 1.0 for 1.005; `new BigDecimal("1.005")` with HALF_UP gives 1.01. `run.sh` compares every line except `java.version`.

## Limitations

One JDK; the probe prints its version so a difference on another JDK is visible. All data is synthetic. Views are my own and do not represent any employer, past or present.
