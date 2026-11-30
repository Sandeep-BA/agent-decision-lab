// Author: Sandeep Belgavi. Companion to https://aicassindra.com/blogs/java/java_default_locale_formatting_traps.html
// Shows which java.lang and java.text calls change with the default locale, and checks the Locale.ROOT fixes.
// Run: java src/LocaleTraps.java          (prints one line per locale)
//      java src/LocaleTraps.java --check  (exits 1 if any machine-readable value depends on the locale)
// Java 17 or newer. Synthetic values from a Belgavi's Book Store order export.
import java.math.BigDecimal;
import java.text.NumberFormat;
import java.text.ParseException;
import java.time.LocalDate;
import java.time.format.DateTimeFormatter;
import java.time.format.DateTimeParseException;
import java.util.Locale;

public class LocaleTraps {
    static final String[] TAGS = {"en-US", "tr-TR", "de-DE", "fr-FR", "hi-IN", "ar-EG"};

    static String sensitive() {
        String parsed;
        try { parsed = String.valueOf(NumberFormat.getInstance().parse("12.50")); }
        catch (ParseException e) { parsed = "ParseException"; }
        String date;
        try { date = LocalDate.parse("05 Oct 2026", DateTimeFormatter.ofPattern("dd MMM yyyy")).toString(); }
        catch (DateTimeParseException e) { date = "DateTimeParseException"; }
        return String.join("|",
            "key=" + "TITLE".toLowerCase(),
            "upper=" + "isbn".toUpperCase(),
            "price=" + String.format("%.2f", 1234.5),
            "grouped=" + String.format("%,d", 1234567),
            "concat=" + 12.5,
            "parse=" + parsed,
            "month=" + LocalDate.of(2026, 10, 5).format(DateTimeFormatter.ofPattern("dd MMM yyyy")),
            "date=" + date);
    }

    static String fixed() {
        return String.join("|",
            "key=" + "TITLE".toLowerCase(Locale.ROOT),
            "upper=" + "isbn".toUpperCase(Locale.ROOT),
            "price=" + String.format(Locale.ROOT, "%.2f", 1234.5),
            "plain=" + new BigDecimal("1234.50").toPlainString(),
            "parse=" + new BigDecimal("12.50"),
            "date=" + LocalDate.parse("05 Oct 2026", DateTimeFormatter.ofPattern("dd MMM yyyy", Locale.ROOT)));
    }

    public static void main(String[] args) {
        boolean check = args.length > 0 && args[0].equals("--check");
        Locale original = Locale.getDefault();
        String reference = null;
        int failures = 0;
        for (String tag : TAGS) {
            Locale.setDefault(Locale.forLanguageTag(tag));
            String s = sensitive(), f = fixed();
            if (reference == null) reference = f;
            if (!f.equals(reference)) failures++;
            if (!check) System.out.println(tag + " sensitive " + s + "\n" + tag + " fixed     " + f);
        }
        Locale.setDefault(original);
        if (check) {
            System.out.println(failures == 0 ? "OK: Locale.ROOT output identical in " + TAGS.length + " locales" : "FAIL: " + failures + " locales differ");
            System.exit(failures == 0 ? 0 : 1);
        }
    }
}
