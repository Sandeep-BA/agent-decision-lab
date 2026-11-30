# The Default Locale Changes Java Output: Dotless i, Decimal Commas and Locale.ROOT

Author: **Sandeep Belgavi**.

Original teaching example for https://aicassindra.com/blogs/java/java_default_locale_formatting_traps.html.

`src/LocaleTraps.java` sets the default locale to six values and prints locale-sensitive calls (`toLowerCase()`, `toUpperCase()`, `String.format`, `NumberFormat.parse`) next to their locale-independent forms. `--check` exits 1 if any fixed form differs between locales.

## Prerequisites

Java 17 or newer on PATH (recorded with JDK 23.0.2 on Windows 11). No build tool needed.

## Commands

From this directory:

```text
java -Dstdout.encoding=UTF-8 src/LocaleTraps.java
java src/LocaleTraps.java --check
sh run.sh
```

## Expected output

`expected-jdk23-windows.txt` is a recorded run: Turkish lower-cases `TITLE` to `tıtle`, German and French format 1234.5 as `1234,50`, and `NumberFormat` parses `12.50` as 1250 (tr, de) or 12 (fr, ar); a `dd MMM yyyy` formatter without a locale cannot parse `05 Oct 2026` under de-DE or tr-TR. The check mode prints `OK: Locale.ROOT output identical in 6 locales`.

## Limitations

Locale data comes from the JDK's CLDR version, so grouping characters can differ slightly on other JDKs. All data is synthetic. Views are my own and do not represent any employer, past or present.
