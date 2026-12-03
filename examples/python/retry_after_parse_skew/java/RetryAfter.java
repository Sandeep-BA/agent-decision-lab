// Author: Sandeep Belgavi. Original teaching example: parse Retry-After (RFC 9110) into a bounded wait.
// Compile and run with JDK 17 or newer:  javac RetryAfter.java && java RetryAfter
import java.time.Duration;
import java.time.LocalDateTime;
import java.time.ZoneOffset;
import java.time.ZonedDateTime;
import java.time.format.DateTimeFormatter;
import java.time.format.DateTimeParseException;
import java.util.List;
import java.util.Locale;
import java.util.Optional;
import java.util.regex.Pattern;

public final class RetryAfter {
    private static final Pattern DIGITS = Pattern.compile("^\\s*([0-9]+)\\s*$");
    private static final List<DateTimeFormatter> FORMATS = List.of(
        DateTimeFormatter.ofPattern("EEE, dd MMM yyyy HH:mm:ss 'GMT'", Locale.ROOT),   // IMF-fixdate
        DateTimeFormatter.ofPattern("dd-MMM-yy HH:mm:ss 'GMT'", Locale.ROOT),          // RFC 850, weekday removed
        DateTimeFormatter.ofPattern("EEE MMM d HH:mm:ss yyyy", Locale.ROOT));          // asctime, spaces collapsed

    static Optional<ZonedDateTime> httpDate(String text, ZonedDateTime now) {
        String t = text.trim().replaceAll("\\s+", " ");
        for (int i = 0; i < FORMATS.size(); i++) {
            try {
                // RFC 850: drop the weekday, because java.time would check it against the 20yy year first.
                String input = i == 1 && t.contains(", ") ? t.substring(t.indexOf(", ") + 2) : t;
                ZonedDateTime d = LocalDateTime.parse(input, FORMATS.get(i)).atZone(ZoneOffset.UTC);
                // "yy" parses into 2000-2099; RFC 9110 says a value more than 50 years ahead is in the past.
                if (i == 1 && d.getYear() > now.getYear() + 50) d = d.minusYears(100);
                return Optional.of(d);
            } catch (DateTimeParseException ignored) { }
        }
        return Optional.empty();
    }

    /** Delay in seconds within [0, cap], or empty when the value cannot be used. */
    static Optional<Duration> delay(String value, ZonedDateTime now, String serverDate, Duration cap) {
        if (value == null) return Optional.empty();
        var m = DIGITS.matcher(value);
        if (m.matches()) {
            try {
                Duration d = Duration.ofSeconds(Long.parseLong(m.group(1)));
                return Optional.of(d.compareTo(cap) > 0 ? cap : d);
            } catch (NumberFormatException tooLong) {
                return Optional.of(cap);
            }
        }
        Optional<ZonedDateTime> at = httpDate(value, now);
        if (at.isEmpty()) return Optional.empty();
        ZonedDateTime reference = serverDate == null ? now : httpDate(serverDate, now).orElse(now);
        Duration d = Duration.between(reference, at.get());
        if (d.isNegative()) d = Duration.ZERO;
        return Optional.of(d.compareTo(cap) > 0 ? cap : d);
    }

    public static void main(String[] args) {
        ZonedDateTime server = ZonedDateTime.of(2026, 11, 28, 10, 0, 0, 0, ZoneOffset.UTC);
        String retryAt = "Sat, 28 Nov 2026 10:01:30 GMT";
        Duration cap = Duration.ofMinutes(5);
        check(delay("120", server, null, cap), 120);
        check(delay("1.5", server, null, cap), -1);
        check(delay("99999999999999999999", server, null, cap), 300);
        check(delay(retryAt, server.plusSeconds(60), null, cap), 30);                                  // client 60 s fast
        check(delay(retryAt, server.plusSeconds(60), "Sat, 28 Nov 2026 10:00:00 GMT", cap), 90);      // uses Date
        check(delay("Sunday, 06-Nov-94 08:49:37 GMT", server, null, cap), 0);
        check(delay("Sun Nov  6 08:49:37 1994", server, null, cap), 0);
        System.out.println("RetryAfter: all checks passed");
    }

    private static void check(Optional<Duration> got, long expectedSeconds) {
        long g = got.map(Duration::getSeconds).orElse(-1L);
        if (g != expectedSeconds) throw new AssertionError("expected " + expectedSeconds + " got " + g);
    }
}
