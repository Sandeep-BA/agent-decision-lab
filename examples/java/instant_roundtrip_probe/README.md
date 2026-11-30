# An Instant Read Back From PostgreSQL Is Not Equal to the One You Wrote: Nanoseconds, Microseconds and Rounding

Author: **Sandeep Belgavi**.

Original teaching example, companion to *An Instant Read Back From PostgreSQL Is Not Equal to the One You Wrote: Nanoseconds, Microseconds and Rounding* (https://aicassindra.com/blogs/java/java_instant_precision_database_roundtrip.html).

`src/RoundingCheck.java` runs offline: it encodes the rounding pgjdbc 42.7.10 applies before sending a timestamp (half up at 500 ns, from `TimestampUtils`) and checks that truncating to microseconds first makes the stored value equal the kept one. `src/InstantRoundTrip.java` measures `Instant.now()` on this machine and writes five instants through `setObject(OffsetDateTime)`, `setTimestamp` and a truncate-first path into a `timestamptz` column, reading each back.

## Prerequisites

JDK 23 (any JDK 17 or newer runs the offline checks). For the database probe: PostgreSQL and the pgjdbc 42.7.10 jar (Maven Central, SHA-1 35100a3f0899551e27af8fed4a3414619a4663b3). A POSIX shell for `run.sh`.

## Commands

From this directory:

```text
sh run.sh
PGJDBC_JAR=/path/to/postgresql-42.7.10.jar PROBE_JDBC_URL="jdbc:postgresql://localhost:5432/scratch?user=scratch" sh run.sh
```

## Expected output

`expected-offline.txt` for the offline checks. `recorded-jdk23-pg18.txt` for the probe (JDK 23.0.2, Windows 11, PostgreSQL 18.4, pgjdbc 42.7.10): `Instant.now()` carried sub-microsecond digits in 19,487 of 20,000 samples but advanced in steps of about 1 ms; `.123456789` came back as `.123457`, `.999999700` as the next whole second, and only truncate-first values compared equal. `run.sh` compares the `write` and `server_literal` lines.

## Limitations

One driver, one server and one machine; other drivers and databases round or truncate differently, so measure the pair you run. All data is synthetic. Views are my own and do not represent any employer, past or present.
