// Probe String.split edge cases on the local JDK. Author: Sandeep Belgavi.
import java.util.Arrays;
import java.util.regex.Pattern;

public class SplitProbe {
    static void show(String label, String[] parts) {
        System.out.println(label + " -> length " + parts.length + " " + Arrays.toString(Arrays.stream(parts).map(s -> "\"" + s + "\"").toArray()));
    }

    public static void main(String[] args) {
        System.out.println("java.version=" + System.getProperty("java.version"));
        String row = "CASE-1042,Jenya,refund,,";
        show("row.split(\",\")", row.split(","));
        show("row.split(\",\", -1)", row.split(",", -1));
        show("row.split(\",\", 0)", row.split(",", 0));
        show("row.split(\",\", 3)", row.split(",", 3));
        show("\",,,\".split(\",\")", ",,,".split(","));
        show("\"\".split(\",\")", "".split(","));
        show("\"\".split(\",\", -1)", "".split(",", -1));
        show("\",a\".split(\",\")", ",a".split(","));
        String piped = "CASE-1042|Jenya|refund";
        show("piped.split(\"|\")", piped.split("|"));
        show("piped.split(\"\\\\|\")", piped.split("\\|"));
        show("piped.split(Pattern.quote(\"|\"))", piped.split(Pattern.quote("|")));
        String dotted = "978.0.13.468599.1";
        show("dotted.split(\".\")", dotted.split("."));
        show("dotted.split(\"\\\\.\")", dotted.split("\\."));
        show("\"a  b\".split(\" \")", "a  b".split(" "));
        show("\"a,,b\".split(\",\")", "a,,b".split(","));
        show("\"a  b\".split(\" +\")", "a  b".split(" +"));
        show("\" a b\".split(\" +\")", " a b".split(" +"));
        show("\"abc\".split(\"\")", "abc".split(""));
        show("Pattern.compile(\",\").split(row, -1)", Pattern.compile(",").split(row, -1));
        System.out.println("Pattern.compile(\",\").splitAsStream(row).count() -> " + Pattern.compile(",").splitAsStream(row).count());
        show("row.splitWithDelimiters(\",\", -1)", row.splitWithDelimiters(",", -1));
    }
}
