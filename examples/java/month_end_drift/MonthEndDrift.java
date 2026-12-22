// Month arithmetic at the end of the month, measured with java.time. Author: Sandeep Belgavi.
// Run: java MonthEndDrift.java          prints the tables
//      java MonthEndDrift.java --check  asserts them

import java.time.LocalDate;
import java.time.Month;
import java.time.Period;
import java.time.YearMonth;
import java.time.temporal.ChronoUnit;
import java.util.ArrayList;
import java.util.List;

public class MonthEndDrift {
    /** Next date from the previous one: the version that drifts. */
    static List<LocalDate> chained(LocalDate first, int count) {
        List<LocalDate> out = new ArrayList<>();
        LocalDate d = first;
        for (int i = 0; i < count; i++) {
            out.add(d);
            d = d.plusMonths(1);
        }
        return out;
    }

    /** Every date from the first one: stable, clamped only in short months. */
    static List<LocalDate> anchored(LocalDate first, int count) {
        List<LocalDate> out = new ArrayList<>();
        for (int i = 0; i < count; i++) out.add(first.plusMonths(i));
        return out;
    }

    /** From a stored anchor day (1 to 31) and the previous month, for systems that keep only the last run. */
    static LocalDate next(LocalDate previous, int anchorDay) {
        if (anchorDay < 1 || anchorDay > 31) throw new IllegalArgumentException("anchorDay must be from 1 to 31");
        YearMonth m = YearMonth.from(previous).plusMonths(1);
        return m.atDay(Math.min(anchorDay, m.lengthOfMonth()));
    }

    /** "Last day of the month" is a different rule from "day 30". */
    static LocalDate nextMonthEnd(LocalDate previous) {
        return YearMonth.from(previous).plusMonths(1).atEndOfMonth();
    }

    /** Start days in 2027 for which adding a months and then b months differs from adding a + b. */
    static int notAssociative(int a, int b) {
        int n = 0;
        for (LocalDate d = LocalDate.of(2027, 1, 1); d.getYear() == 2027; d = d.plusDays(1))
            if (!d.plusMonths(a).plusMonths(b).equals(d.plusMonths(a + b))) n++;
        return n;
    }

    /** Start days in 2027 that do not return to themselves after plusMonths(1).minusMonths(1). */
    static int notReversible() {
        int n = 0;
        for (LocalDate d = LocalDate.of(2027, 1, 1); d.getYear() == 2027; d = d.plusDays(1))
            if (!d.plusMonths(1).minusMonths(1).equals(d)) n++;
        return n;
    }

    /** Start days in 2027 whose chained schedule has moved to another day of the month after 12 steps. */
    static int driftedAfterAYear() {
        int n = 0;
        for (LocalDate d = LocalDate.of(2027, 1, 1); d.getYear() == 2027; d = d.plusDays(1))
            if (!chained(d, 13).get(12).equals(d.plusMonths(12))) n++;
        return n;
    }

    static int checks = 0;

    static void check(boolean ok, String what) {
        if (!ok) throw new AssertionError(what);
        checks++;
    }

    public static void main(String[] args) {
        LocalDate first = LocalDate.of(2027, 1, 31);
        if (args.length > 0 && args[0].equals("--check")) {
            check(first.plusMonths(1).plusMonths(1).equals(LocalDate.of(2027, 3, 28)), "two single steps");
            check(first.plusMonths(2).equals(LocalDate.of(2027, 3, 31)), "one double step");
            check(chained(first, 12).stream().skip(1).allMatch(d -> d.getDayOfMonth() == 28), "chained stays on 28");
            LocalDate d = first;
            for (LocalDate want : anchored(first, 60)) {
                check(d.equals(want), "stored anchor day equals counting from the first date");
                d = next(d, 31);
            }
            check(next(LocalDate.of(2028, 1, 30), 30).equals(LocalDate.of(2028, 2, 29)), "leap year");
            check(nextMonthEnd(LocalDate.of(2027, 2, 28)).equals(LocalDate.of(2027, 3, 31)), "month end rule");
            check(next(LocalDate.of(2027, 2, 28), 30).equals(LocalDate.of(2027, 3, 30)), "day 30 rule");
            check(notAssociative(1, 1) == 7 && notReversible() == 7 && driftedAfterAYear() == 19, "counts in 2027: "
                    + notAssociative(1, 1) + " " + notReversible() + " " + driftedAfterAYear());
            check(ChronoUnit.MONTHS.between(first, LocalDate.of(2027, 2, 28)) == 0, "between is not the inverse of plus");
            System.out.println(checks + " checks passed");
            return;
        }
        System.out.println("Java " + Runtime.version().feature());
        System.out.println("month      chained     anchored    stored day 31  month end");
        List<LocalDate> a = chained(first, 7), b = anchored(first, 7);
        LocalDate s = first, e = first;
        for (int i = 0; i < 7; i++) {
            System.out.printf("%-9s  %s  %s  %s     %s%n", b.get(i).getMonth(), a.get(i), b.get(i), s, e);
            s = next(s, 31);
            e = nextMonthEnd(e);
        }
        System.out.println("start days in 2027 where plusMonths(1).plusMonths(1) differs from plusMonths(2): " + notAssociative(1, 1));
        System.out.println("start days in 2027 where plusMonths(1).minusMonths(1) does not return: " + notReversible());
        System.out.println("start days in 2027 whose chained schedule is on another day after 12 steps: " + driftedAfterAYear());
        System.out.println("MONTHS.between(2027-01-31, 2027-02-28) = " + ChronoUnit.MONTHS.between(first, LocalDate.of(2027, 2, 28)));
        System.out.println("Period.between(2027-01-31, 2027-03-01) = " + Period.between(first, LocalDate.of(2027, 3, 1)));
        System.out.println("2027-01-31 + P1M1D = " + first.plus(Period.of(0, 1, 1)) + ", + 1 day + 1 month = " + first.plusDays(1).plusMonths(1));
        System.out.println("2028-02-29 + 1 year = " + LocalDate.of(2028, Month.FEBRUARY, 29).plusYears(1) + ", + 4 years = " + LocalDate.of(2028, 2, 29).plusYears(4)
                + ", + 1 year four times = " + LocalDate.of(2028, 2, 29).plusYears(1).plusYears(1).plusYears(1).plusYears(1));
    }
}
