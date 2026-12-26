# date_resolver_styles

**Author: Sandeep Belgavi**

Companion to the guide *Java DateTimeFormatter SMART Mode Turns 31 April Into 30 April* on aicassindra.com
(https://aicassindra.com/blogs/java/java_datetimeformatter_smart_strict_dates.html).

`DateResolverStyles.java` parses valid and impossible dates with every `ResolverStyle`, with `uuuu` and `yyyy`, and with the old `SimpleDateFormat`. `StrictDates.java` holds a strict parser and a round-trip check that finds dates an existing SMART formatter changed.

All data is synthetic. No secrets are needed; `.env.example` holds no credentials.

Files: DateResolverStyles.java, StrictDates.java, measured.txt, expected_output.txt, .env.example.

## Prerequisites

JDK 17 or newer (recorded with JDK 23.0.2). No libraries.

## Run

```
java StrictDates.java
java DateResolverStyles.java
```

## Expected output

`expected_output.txt` for StrictDates (five checks) and `measured.txt` for the 65 recorded parses. SMART accepted all 13 impossible days of 2026 and 2028; STRICT accepted none.

## Tests

StrictDates checks itself and exits non-zero on failure: valid dates, impossible days, a leap day, the round trip, and every day number of 2026 to 2028.

## Limitations

- Dates and one 24:00 case. Zones, offsets and locale-specific month names are not covered.
- The round-trip check assumes a zero-padded pattern; with optional parts, compare fields instead of text.
