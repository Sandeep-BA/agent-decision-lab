// A request check for Micronaut 5.3.0 to 5.3.2: refuse an encoded slash or backslash in a path
// segment before routing. Author: Sandeep Belgavi. JDK only; `java SegmentGuard.java` runs its checks.
import java.util.List;
import java.util.Locale;

public class SegmentGuard {
    /** True when any raw path segment carries an encoded separator: %2F or %5C, any case. */
    static boolean hasEncodedSeparator(String rawPath) {
        String p = rawPath.toLowerCase(Locale.ROOT);
        int q = p.indexOf('?');
        if (q >= 0) p = p.substring(0, q);
        return p.contains("%2f") || p.contains("%5c");
    }

    /** True when a raw segment decodes to a dot segment: ".", "..", "%2e", "%2e%2e" and mixes. */
    static boolean hasDotSegment(String rawPath) {
        for (String seg : rawPath.split("/", -1)) {
            String s = seg.toLowerCase(Locale.ROOT).replace("%2e", ".");
            if (s.equals(".") || s.equals("..")) return true;
        }
        return false;
    }

    static boolean refuse(String rawPath) {
        return hasEncodedSeparator(rawPath) || hasDotSegment(rawPath);
    }

    public static void main(String[] args) {
        List<String[]> cases = List.of(
            new String[]{"/files/report.pdf", "allow"},
            new String[]{"/files/a%2Fb", "refuse"},
            new String[]{"/files/a%2fb", "refuse"},
            new String[]{"/files/a%5Cb", "refuse"},
            new String[]{"/files/a%25b", "allow"},
            new String[]{"/files/%2e%2e", "refuse"},
            new String[]{"/files/..%2F..%2Fadmin", "refuse"},
            new String[]{"/stores/geetha/cases/CASE-1601?next=a%2Fb", "allow"});
        int failures = 0;
        for (String[] c : cases) {
            String got = refuse(c[0]) ? "refuse" : "allow";
            boolean ok = got.equals(c[1]);
            if (!ok) failures++;
            System.out.printf("%-44s %-7s %s%n", c[0], got, ok ? "ok" : "EXPECTED " + c[1]);
        }
        System.out.println(failures == 0 ? "all checks passed" : failures + " checks failed");
        if (failures != 0) System.exit(1);
    }
}
