# month_end_drift

**Author: Sandeep Belgavi**

Companion to the guide *Adding One Month Twice Is Not Adding Two Months in Java* on aicassindra.com
(https://aicassindra.com/blogs/java/java_plusmonths_month_end_drift.html).

`MonthEndDrift.java` compares a chain of `plusMonths(1)` with dates computed from a fixed anchor, and counts the start dates of 2027 for which the two disagree.

Files: MonthEndDrift.java, expected_output.txt, .env.example.

## Prerequisites

JDK 17 or newer; recorded with JDK 23.0.2 on Windows 11. No build tool and no dependencies.

## Run

```
java MonthEndDrift.java
java MonthEndDrift.java --check
```

## Expected output

```
Java 23
month      chained     anchored    stored day 31  month end
JANUARY    2027-01-31  2027-01-31  2027-01-31     2027-01-31
FEBRUARY   2027-02-28  2027-02-28  2027-02-28     2027-02-28
MARCH      2027-03-28  2027-03-31  2027-03-31     2027-03-31
APRIL      2027-04-28  2027-04-30  2027-04-30     2027-04-30
MAY        2027-05-28  2027-05-31  2027-05-31     2027-05-31
JUNE       2027-06-28  2027-06-30  2027-06-30     2027-06-30
JULY       2027-07-28  2027-07-31  2027-07-31     2027-07-31
start days in 2027 where plusMonths(1).plusMonths(1) differs from plusMonths(2): 7
start days in 2027 where plusMonths(1).minusMonths(1) does not return: 7
start days in 2027 whose chained schedule is on another day after 12 steps: 19
MONTHS.between(2027-01-31, 2027-02-28) = 0
Period.between(2027-01-31, 2027-03-01) = P1M1D
2027-01-31 + P1M1D = 2027-03-01, + 1 day + 1 month = 2027-03-01
2028-02-29 + 1 year = 2029-02-28, + 4 years = 2032-02-29, + 1 year four times = 2032-02-28
68 checks passed
```

## Tests

`--check` runs 68 assertions on the schedules, the counts for 2027, the leap day and `ChronoUnit.MONTHS`.

## Limitations

- Dates only, no time zones or business-day rules.
- The counts are for start dates in 2027.
