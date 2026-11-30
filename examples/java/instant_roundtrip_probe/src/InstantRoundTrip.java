// Author: Sandeep Belgavi. Measure Instant precision and a timestamptz round trip through pgjdbc.
import java.sql.*;
import java.time.*;
import java.time.temporal.ChronoUnit;
import java.util.*;

public class InstantRoundTrip {
    public static void main(String[] args) throws Exception {
        String url = args.length > 0 ? args[0] : "jdbc:postgresql://localhost:55448/postgres?user=postgres";
        System.out.println("java.version=" + System.getProperty("java.version") + " os=" + System.getProperty("os.name"));
        // 1. What precision does Instant.now() carry on this machine?
        int subMicro = 0, subMilli = 0, n = 20000;
        long minStep = Long.MAX_VALUE;
        Instant prev = Instant.now();
        for (int i = 0; i < n; i++) {
            Instant t = Instant.now();
            if (t.getNano() % 1000 != 0) subMicro++;
            if (t.getNano() % 1_000_000 != 0) subMilli++;
            long d = Duration.between(prev, t).toNanos();
            if (d > 0 && d < minStep) minStep = d;
            prev = t;
        }
        System.out.println("instant_now_samples=" + n + " with_sub_millisecond_digits=" + subMilli + " with_sub_microsecond_digits=" + subMicro + " smallest_nonzero_step_ns=" + minStep);
        System.out.println("clock_systemUTC_class=" + Clock.systemUTC().getClass().getName());
        try (Connection c = DriverManager.getConnection(url)) {
            System.out.println("driver=" + c.getMetaData().getDriverVersion() + " server=" + c.getMetaData().getDatabaseProductVersion());
            try (Statement s = c.createStatement()) {
                s.execute("drop table if exists events");
                s.execute("create table events(id int primary key, at timestamptz not null)");
            }
            String[] samples = {"2026-11-08T09:15:30.123456789Z", "2026-11-08T09:15:30.123456499Z", "2026-11-08T09:15:30.123456500Z", "2026-11-08T09:15:30.999999700Z", "2026-11-08T09:15:30.123456000Z"};
            int id = 0;
            for (String raw : samples) {
                Instant written = Instant.parse(raw);
                for (String mode : new String[]{"OffsetDateTime", "Timestamp", "truncatedTo(MICROS)"}) {
                    id++;
                    try (PreparedStatement ps = c.prepareStatement("insert into events values (?, ?)")) {
                        ps.setInt(1, id);
                        switch (mode) {
                            case "OffsetDateTime" -> ps.setObject(2, written.atOffset(ZoneOffset.UTC));
                            case "Timestamp" -> ps.setTimestamp(2, Timestamp.from(written));
                            default -> ps.setObject(2, written.truncatedTo(ChronoUnit.MICROS).atOffset(ZoneOffset.UTC));
                        }
                        ps.executeUpdate();
                    }
                    Instant read;
                    try (PreparedStatement ps = c.prepareStatement("select at from events where id = ?")) {
                        ps.setInt(1, id);
                        try (ResultSet rs = ps.executeQuery()) { rs.next(); read = rs.getObject(1, OffsetDateTime.class).toInstant(); }
                    }
                    Instant expected = mode.startsWith("truncated") ? written.truncatedTo(ChronoUnit.MICROS) : written;
                    System.out.println("write=" + raw + " via=" + mode + " read=" + read + " equals_written=" + read.equals(written) + " equals_after_truncation=" + read.equals(written.truncatedTo(ChronoUnit.MICROS)) + " equals_expected=" + read.equals(expected));
                }
            }
            // 2. Server-side: a literal with nanoseconds is rounded, not truncated.
            try (Statement s = c.createStatement(); ResultSet rs = s.executeQuery("select '2026-11-08 09:15:30.1234565+00'::timestamptz at time zone 'UTC', '2026-11-08 09:15:30.1234564+00'::timestamptz at time zone 'UTC', '2026-11-08 09:15:30.9999996+00'::timestamptz at time zone 'UTC'")) {
                rs.next();
                System.out.println("server_literal_rounding=" + rs.getString(1) + " | " + rs.getString(2) + " | " + rs.getString(3));
            }
        }
    }
}
