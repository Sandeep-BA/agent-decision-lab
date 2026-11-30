// Author: Sandeep Belgavi. The guide's return-record parser and its checks (no test framework needed).
import java.util.regex.Pattern;

public class ReturnRecordTest {
    record ReturnRecord(String caseId, String customer, String action, Long refundCents, String note) {
        private static final Pattern COMMA = Pattern.compile(Pattern.quote(","));

        static ReturnRecord parse(String line) {
            String[] f = COMMA.split(line, -1);
            if (f.length != 5) throw new IllegalArgumentException("expected 5 fields, got " + f.length + ": " + line);
            if (!f[0].startsWith("CASE-")) throw new IllegalArgumentException("bad case id: " + line);
            Long cents = f[3].isEmpty() ? null : Long.valueOf(f[3]);
            return new ReturnRecord(f[0], f[1], f[2], cents, f[4]);
        }
    }

    static int failures = 0;

    static void check(String name, boolean ok) {
        System.out.println((ok ? "PASS " : "FAIL ") + name);
        if (!ok) failures++;
    }

    static String error(String line) {
        try { ReturnRecord.parse(line); return "no error"; } catch (IllegalArgumentException e) { return e.getMessage(); }
    }

    public static void main(String[] args) {
        ReturnRecord full = ReturnRecord.parse("CASE-1042,Jenya,refund,1299,cover torn");
        check("complete line", full.refundCents() == 1299L && full.note().equals("cover torn"));
        ReturnRecord empty = ReturnRecord.parse("CASE-1042,Jenya,refund,,");
        check("two trailing empty fields kept", empty.refundCents() == null && empty.note().isEmpty());
        check("four fields rejected", error("CASE-1043,Tanishka,return,").equals("expected 5 fields, got 4: CASE-1043,Tanishka,return,"));
        check("empty line rejected with 1 field", error("").equals("expected 5 fields, got 1: "));
        check("bad case id rejected", error("ORD-1,Geetha,refund,,").startsWith("bad case id"));
        check("default split drops trailing fields", "CASE-1042,Jenya,refund,,".split(",").length == 3);
        check("unescaped dot gives empty array", "978.0.13.468599.1".split(".").length == 0);
        check("unescaped pipe splits every character", "CASE-1042|Jenya|refund".split("|").length == 22);
        if (failures > 0) System.exit(1);
        System.out.println("all checks passed");
    }
}
