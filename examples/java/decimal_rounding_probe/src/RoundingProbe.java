// Author: Sandeep Belgavi. Original probe: how the same double prints through five rounding paths.
// Run: java src/RoundingProbe.java   (JDK 17 or newer; single-file source launch, no dependencies)
// Output is locale-independent: every formatter below is given Locale.ROOT explicitly.
import java.math.BigDecimal;
import java.math.RoundingMode;
import java.text.DecimalFormat;
import java.text.DecimalFormatSymbols;
import java.util.Locale;

public class RoundingProbe {
    static String pad(String s, int n) { return String.format(Locale.ROOT, "%-" + n + "s", s); }

    public static void main(String[] args) {
        DecimalFormatSymbols root = DecimalFormatSymbols.getInstance(Locale.ROOT);
        DecimalFormat byDefault = new DecimalFormat("0.00", root);
        DecimalFormat halfUp = new DecimalFormat("0.00", root);
        halfUp.setRoundingMode(RoundingMode.HALF_UP);
        System.out.println("java.version " + System.getProperty("java.version"));
        System.out.println("DecimalFormat default rounding mode: " + byDefault.getRoundingMode());
        System.out.println(pad("double", 7) + pad("exact binary value (new BigDecimal(double))", 58)
            + pad("DF default", 11) + pad("DF HALF_UP", 11) + pad("%.2f", 6) + pad("valueOf+HALF_UP", 16) + "Math.round(x*100)/100");
        double[] values = {4.125, 4.135, 4.145, 0.125, 1.005, 2.675, 1.115, 8.325};
        for (double x : values) {
            String exact = new BigDecimal(x).toPlainString();
            String viaValueOf = BigDecimal.valueOf(x).setScale(2, RoundingMode.HALF_UP).toPlainString();
            String naive = String.valueOf(Math.round(x * 100) / 100.0);
            System.out.println(pad(Double.toString(x), 7) + pad(exact, 58) + pad(byDefault.format(x), 11)
                + pad(halfUp.format(x), 11) + pad(String.format(Locale.ROOT, "%.2f", x), 6) + pad(viaValueOf, 16) + naive);
        }
        // Decimal inputs that never pass through a double.
        System.out.println("BigDecimal(\"1.005\") HALF_UP -> " + new BigDecimal("1.005").setScale(2, RoundingMode.HALF_UP));
        System.out.println("BigDecimal(\"4.125\") HALF_EVEN -> " + new BigDecimal("4.125").setScale(2, RoundingMode.HALF_EVEN));
        System.out.println("BigDecimal(\"4.125\") HALF_UP -> " + new BigDecimal("4.125").setScale(2, RoundingMode.HALF_UP));
        // An average of whole-number ratings, computed exactly and then rounded once.
        int[] ratings = {5, 4, 4, 4, 4, 4, 4, 4};  // 33 / 8 = 4.125
        int sum = 0;
        for (int r : ratings) sum += r;
        BigDecimal avg = new BigDecimal(sum).divide(new BigDecimal(ratings.length), 3, RoundingMode.UNNECESSARY);
        System.out.println("ratings average exact " + avg + " -> HALF_UP " + avg.setScale(2, RoundingMode.HALF_UP)
            + ", DecimalFormat default " + byDefault.format(sum / (double) ratings.length));
        // Default locale: the same pattern without explicit symbols follows the JVM locale.
        DecimalFormat german = new DecimalFormat("0.00", DecimalFormatSymbols.getInstance(Locale.GERMANY));
        System.out.println("Locale.GERMANY symbols: " + german.format(4.135));
    }
}
