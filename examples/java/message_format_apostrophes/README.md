# message_format_apostrophes

**Author: Sandeep Belgavi**

Companion to the guide *Java MessageFormat: One Apostrophe Hides an Argument, and Ids Get Commas* on aicassindra.com
(https://aicassindra.com/blogs/java/java_messageformat_apostrophes_ids.html).

`MessageFormatProbe.java` formats about 30 patterns with apostrophes, numbers, dates and six locales. `PatternCheck.java` finds single apostrophes and hidden arguments in a pattern and checks itself.

All data is synthetic. No secrets are needed; `.env.example` holds no credentials.

Files: PatternCheck.java, MessageFormatProbe.java, measured.txt, expected_output.txt, .env.example.

## Prerequisites

JDK 19 or newer for the probe; PatternCheck uses nothing newer than JDK 17. Both were run with JDK 23.0.2. No libraries.

## Run

```
java PatternCheck.java
java -Dstdout.encoding=UTF-8 MessageFormatProbe.java
```

## Expected output

`expected_output.txt` for PatternCheck (seven checks) and `measured.txt` for the probe.

## Tests

PatternCheck checks itself and exits non-zero on failure: clean patterns, hidden arguments, doubled and typographic apostrophes, quoted braces, unquoted JSON, and number grouping.

## Limitations

- The argument count cannot see a skipped lower index: a pattern with only `{1}` counts as two.
- Locale output depends on the CLDR data of the JDK.
- ICU MessageFormat has other quoting rules and is not covered.
