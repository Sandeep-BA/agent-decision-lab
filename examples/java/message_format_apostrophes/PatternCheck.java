import java.text.MessageFormat;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/** Finds MessageFormat patterns that lose apostrophes or arguments. Author: Sandeep Belgavi. */
public class PatternCheck {
    /** Problems of one pattern that is formatted with the given number of arguments. */
    static List<String> check(String pattern, int arguments) {
        List<String> problems = new ArrayList<>();
        for (int i = 0; i < pattern.length(); i++) {
            if (pattern.charAt(i) != '\'') continue;
            if (i + 1 < pattern.length() && pattern.charAt(i + 1) == '\'') { i++; continue; }
            int close = pattern.indexOf('\'', i + 1);
            String quoted = close < 0 ? pattern.substring(i + 1) : pattern.substring(i + 1, close);
            boolean onlySyntax = close >= 0 && quoted.matches("[{}]+");
            if (!onlySyntax) problems.add("single apostrophe at " + i);
            if (close < 0) break;
            i = close;
        }
        try {
            int seen = new MessageFormat(pattern, Locale.ROOT).getFormatsByArgumentIndex().length;
            if (seen != arguments) problems.add("uses " + seen + " argument positions, expected " + arguments);
        } catch (IllegalArgumentException e) {
            problems.add("does not parse: " + e.getMessage());
        }
        return problems;
    }

    static void expect(String name, boolean ok) {
        System.out.println((ok ? "ok " : "FAILED ") + name);
        if (!ok) System.exit(1);
    }

    public static void main(String[] args) {
        Map<String, Integer> catalogue = new LinkedHashMap<>();
        catalogue.put("Case {0} is open, owner {1}", 2);
        catalogue.put("Case {0} isn't closed, owner {1}", 2);
        catalogue.put("Case {0} isn''t closed, owner {1}", 2);
        catalogue.put("Case {0} isn\u2019t closed, owner {1}", 2);
        catalogue.put("Body '{'\"id\": \"{0}\"'}'", 1);
        catalogue.put("Body {\"id\": {0}}", 1);
        catalogue.forEach((p, n) -> System.out.println(p.replace('\u2019', '~') + "  ->  " + check(p, n)));
        expect("a clean pattern passes", check("Case {0} is open, owner {1}", 2).isEmpty());
        expect("an apostrophe that hides an argument is reported twice", check("Case {0} isn't closed, owner {1}", 2).size() == 2);
        expect("an apostrophe after the last argument is reported once", check("Case {0} isn't closed", 1).size() == 1);
        expect("doubled and typographic apostrophes pass", check("It''s {0}", 1).isEmpty() && check("It\u2019s {0}", 1).isEmpty());
        expect("quoted braces pass", check("Body '{'\"id\": \"{0}\"'}'", 1).isEmpty());
        expect("unquoted JSON does not parse", check("Body {\"id\": {0}}", 1).get(0).startsWith("does not parse"));
        expect("a number is grouped and a string is not",
            new MessageFormat("{0}", Locale.US).format(new Object[] {12345678L}).equals("12,345,678")
            && new MessageFormat("{0}", Locale.US).format(new Object[] {"12345678"}).equals("12345678"));
        System.out.println("7 checks passed");
    }
}
