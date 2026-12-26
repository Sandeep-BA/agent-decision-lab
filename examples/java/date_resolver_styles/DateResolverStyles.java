import java.time.*;
import java.time.format.*;
import java.util.*;

/** Author: Sandeep Belgavi. Which invalid dates each ResolverStyle accepts. Run: java DateResolverStyles.java */
public class DateResolverStyles {
    static String parse(DateTimeFormatter f, String s) {
        try { return LocalDate.parse(s, f).toString(); }
        catch (DateTimeParseException e) { return "refused: " + e.getMessage().replace("Text '" + s + "' could not be parsed", "").replaceFirst("^(: | at )", ""); }
    }

    public static void main(String[] a) {
        String[] iso = {"2026-02-28", "2026-02-29", "2026-02-31", "2026-04-31", "2026-02-32", "2026-13-01", "2028-02-29"};
        for (ResolverStyle r : ResolverStyle.values()) {
            for (String p : List.of("uuuu-MM-dd", "yyyy-MM-dd")) {
                DateTimeFormatter f = DateTimeFormatter.ofPattern(p, Locale.ROOT).withResolverStyle(r);
                for (String s : iso) System.out.println(r + " | " + p + " | " + s + " | " + parse(f, s));
            }
        }
        for (String s : iso) System.out.println("ISO_LOCAL_DATE | built in | " + s + " | " + parse(DateTimeFormatter.ISO_LOCAL_DATE, s));
        DateTimeFormatter dmy = DateTimeFormatter.ofPattern("dd/MM/uuuu", Locale.ROOT);
        System.out.println("default style of ofPattern | " + dmy.getResolverStyle());
        for (String s : List.of("31/04/2026", "04/31/2026", "05/04/2026")) System.out.println("ofPattern default | dd/MM/uuuu | " + s + " | " + parse(dmy, s));
        DateTimeFormatter t = DateTimeFormatter.ofPattern("uuuu-MM-dd HH:mm", Locale.ROOT);
        for (ResolverStyle r : ResolverStyle.values()) {
            for (String s : List.of("2026-12-31 24:00", "2026-12-31 24:01")) {
                String out;
                try { out = LocalDateTime.parse(s, t.withResolverStyle(r)).toString(); } catch (DateTimeParseException e) { out = "refused"; }
                System.out.println(r + " | time | " + s + " | " + out);
            }
        }
        var sdf = new java.text.SimpleDateFormat("yyyy-MM-dd", Locale.ROOT);
        try { System.out.println("SimpleDateFormat lenient | 2026-02-31 | " + sdf.format(sdf.parse("2026-02-31"))); } catch (Exception e) { System.out.println(e); }
        sdf.setLenient(false);
        try { System.out.println("SimpleDateFormat strict | 2026-02-31 | " + sdf.format(sdf.parse("2026-02-31"))); } catch (Exception e) { System.out.println("SimpleDateFormat strict | 2026-02-31 | refused"); }
        try { System.out.println("SimpleDateFormat strict | 2026-02-28 and more | " + sdf.format(sdf.parse("2026-02-28 and more"))); } catch (Exception e) { System.out.println(e); }
        // Every day-of-month 1..31 in every month of 2026 and 2028: how many invalid dates does each style accept?
        for (ResolverStyle r : ResolverStyle.values()) {
            int accepted = 0, invalid = 0;
            DateTimeFormatter f = DateTimeFormatter.ofPattern("uuuu-MM-dd", Locale.ROOT).withResolverStyle(r);
            for (int y : new int[]{2026, 2028}) for (int m = 1; m <= 12; m++) for (int d = YearMonth.of(y, m).lengthOfMonth() + 1; d <= 31; d++) {
                invalid++;
                if (!parse(f, "%d-%02d-%02d".formatted(y, m, d)).startsWith("refused")) accepted++;
            }
            System.out.println("invalid dates accepted | " + r + " | " + accepted + " of " + invalid);
        }
    }
}
