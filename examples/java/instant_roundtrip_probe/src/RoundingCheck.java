// Author: Sandeep Belgavi. Offline checks (no database): the fix is to choose the stored precision before writing.
import java.time.*;
import java.time.temporal.ChronoUnit;

public class RoundingCheck {
    /** The value the application keeps and compares: already at the database's microsecond precision. */
    static Instant atDatabasePrecision(Instant t) {
        return t.truncatedTo(ChronoUnit.MICROS);
    }

    /** What pgjdbc 42.7.10 sends for a value with nanoseconds: rounded half up to the microsecond (TimestampUtils). */
    static Instant driverRounding(Instant t) {
        long nanosOfMicro = t.getNano() % 1000;
        Instant floor = t.minusNanos(nanosOfMicro);
        return nanosOfMicro > 499 ? floor.plusNanos(1000) : floor;
    }

    static void check(boolean ok, String what) {
        if (!ok) throw new AssertionError(what);
        System.out.println("ok " + what);
    }

    public static void main(String[] args) {
        Instant raw = Instant.parse("2026-11-08T09:15:30.123456789Z");
        check(!driverRounding(raw).equals(raw), "a nanosecond Instant does not survive the driver's rounding");
        check(driverRounding(raw).equals(Instant.parse("2026-11-08T09:15:30.123457Z")), ".123456789 rounds up to .123457");
        check(driverRounding(Instant.parse("2026-11-08T09:15:30.999999700Z")).equals(Instant.parse("2026-11-08T09:15:31Z")), "rounding can carry into the next second");
        Instant kept = atDatabasePrecision(raw);
        check(driverRounding(kept).equals(kept), "a value truncated first is stored unchanged");
        check(!atDatabasePrecision(raw).equals(driverRounding(raw)), "truncating and rounding disagree on the last digit");
        // Tests should not depend on the machine clock's precision: use a fixed Clock at the stored precision.
        Clock fixed = Clock.fixed(Instant.parse("2026-11-08T09:15:30.123456Z"), ZoneOffset.UTC);
        check(atDatabasePrecision(Instant.now(fixed)).equals(Instant.now(fixed)), "a fixed clock at microsecond precision needs no truncation");
        System.out.println("all checks passed");
    }
}
