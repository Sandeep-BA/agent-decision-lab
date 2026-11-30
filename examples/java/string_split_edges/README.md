# Java String.split Drops Trailing Empty Fields and Reads Its Argument as a Regex

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Java String.split Drops Trailing Empty Fields and Reads Its Argument as a Regex* (https://aicassindra.com/blogs/java/java_string_split_trailing_empty_regex.html).

`src/SplitProbe.java` and `src/TokProbe.java` print what `String.split`, `Pattern.split`, `splitAsStream`, `splitWithDelimiters`, `StringTokenizer` and `Scanner` return for the guide's records. `src/ReturnRecordTest.java` holds the guide's parser and checks it against complete, short, empty and malformed lines.

## Prerequisites

JDK 21 or newer (`splitWithDelimiters`); recorded with JDK 23.0.2 on Windows 11. A POSIX shell for `run.sh`.

## Commands

From this directory:

```text
sh run.sh
```

## Expected output

`expected-jdk23.txt`; `run.sh` compares the probe output with it (the java.version line excluded) and then runs the parser checks, which print `all checks passed`.

## Limitations

One JDK version recorded; the behaviour is specified in the Javadoc. Real CSV with quoted fields needs a CSV parser, as the guide explains. All data is synthetic. Views are my own and do not represent any employer, past or present.
