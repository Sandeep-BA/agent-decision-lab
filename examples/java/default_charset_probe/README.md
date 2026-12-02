# Java's UTF-8 Default Can Corrupt Legacy Files After an Upgrade

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Java's UTF-8 Default Can Corrupt Legacy Files After an Upgrade* (https://aicassindra.com/blogs/java/java_default_charset_utf8_jep400.html).

`CharsetProbe.java` reads an eight-byte windows-1252 file (`Café £5` and a newline: `43 61 66 E9 20 A3 35 0A`) the ways legacy code usually does: `new FileReader(file)` with the implicit default charset, an explicit windows-1252 reader, `Files.readAllLines(file)`, and `String.getBytes()` with no charset. The `--check` mode starts the probe three times (no flag, `-Dfile.encoding=COMPAT`, `-Dfile.encoding=UTF-8`), asserts the JEP 400 behaviour that holds on any JDK 18+ host, and on a JDK 23 host whose `native.encoding` is Cp1252 also compares every line with the recorded run in `expected-jdk23-windows-cp1252.txt`.

## Prerequisites

JDK 18 or newer (recorded with JDK 23.0.2 on Windows 11, English locale; see `.java-version`). No dependencies.

## Commands

From this directory:

```text
javac -encoding UTF-8 -d out CharsetProbe.java
java -cp out CharsetProbe --check
```

The command exits 0 when every check passes. `orders-cp1252.bin` is the input file; if it is missing, `--check` writes it from the hex constant in the source and then verifies the bytes. Set `WRITE_RECORD=1` to overwrite the recorded output with the current host's run.

## Expected output

On every JDK 18+ host: the default charset is UTF-8; `FileReader` returns U+FFFD for both legacy bytes without an exception; the explicit windows-1252 reader returns `é` and `£`; `Files.readAllLines` throws `MalformedInputException` in all three runs; `getBytes()` gives 5 bytes; `-Dfile.encoding=UTF-8` matches the default run; under `COMPAT` the default charset equals `native.encoding`. On a windows-1252 host, `COMPAT` also restores the old reading and gives 4 bytes.

## Limitations

Compile with `javac` as shown. When the same file was run through the single-file source launcher (`java CharsetProbe.java`) with `-Dfile.encoding=COMPAT` on JDK 23.0.2, the `"Café"` literal arrived as five characters, so that mode is not used here. The recorded file describes one Windows host; Linux and macOS hosts with UTF-8 locales skip that comparison and also run the portable checks. Console behaviour, file names and native interfaces are reported, not tested. Views are my own and do not represent any employer, past or present.

## Configuration

`.env.example` documents that the example needs no settings or secrets.
