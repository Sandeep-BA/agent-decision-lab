import java.time.*;
import java.time.format.*;
import java.util.*;

/** Author: Sandeep Belgavi. A strict parser, a round-trip check for existing SMART formatters, and their tests. Run: java StrictDates.java */
public class StrictDates {
    static final DateTimeFormatter STRICT = DateTimeFormatter.ofPattern("dd/MM/uuuu", Locale.ROOT).withResolverStyle(ResolverStyle.STRICT);

    static LocalDate parseStrict(String s) { return LocalDate.parse(s, STRICT); }

    /** True when a formatter silently changed the date: the text it prints back differs from the text it read. */
    static boolean wasAdjusted(String s, DateTimeFormatter f) { return !f.format(LocalDate.parse(s, f)).equals(s); }

    static int checks = 0;
    static void check(boolean ok, String what) { if (!ok) throw new AssertionError(what); checks++; System.out.println("ok " + what); }
    static boolean refuses(String s) { try { parseStrict(s); return false; } catch (DateTimeParseException e) { return true; } }

    public static void main(String[] a) {
        var smart = DateTimeFormatter.ofPattern("dd/MM/uuuu", Locale.ROOT);
        check(parseStrict("28/02/2026").equals(LocalDate.of(2026, 2, 28)), "a valid date parses");
        check(refuses("31/04/2026") && refuses("29/02/2026"), "impossible days are refused");
        check(parseStrict("29/02/2028").getDayOfMonth() == 29, "29 February in a leap year parses");
        check(wasAdjusted("31/04/2026", smart) && !wasAdjusted("30/04/2026", smart), "the round-trip check finds an adjusted date");
        int bad = 0, caught = 0, good = 0, kept = 0;
        for (int y = 2026; y <= 2028; y++) for (int m = 1; m <= 12; m++) for (int d = 1; d <= 31; d++) {
            String s = "%02d/%02d/%d".formatted(d, m, y);
            if (d <= YearMonth.of(y, m).lengthOfMonth()) { good++; if (!refuses(s) && !wasAdjusted(s, smart)) kept++; }
            else { bad++; if (refuses(s) && wasAdjusted(s, smart)) caught++; }
        }
        check(good == kept && bad == caught, "every day of 2026 to 2028: " + kept + " valid dates kept, " + caught + " impossible dates caught");
        System.out.println(checks + " checks passed");
    }
}
