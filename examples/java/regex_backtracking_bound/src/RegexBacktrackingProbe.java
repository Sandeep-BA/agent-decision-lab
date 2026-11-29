// Author: Sandeep Belgavi. Original probe: count how many characters java.util.regex reads while
// matching, for patterns that do and do not backtrack catastrophically, and stop a match with a budget.
// The counts are deterministic for one JDK build; elapsed time is printed separately and varies.
import java.util.regex.Matcher;
import java.util.regex.Pattern;

public final class RegexBacktrackingProbe {

    /** A CharSequence that counts reads and throws once a read budget is spent. */
    static final class BudgetedChars implements CharSequence {
        private final CharSequence text;
        private final long budget;
        private final long[] reads;

        BudgetedChars(CharSequence text, long budget, long[] reads) {
            this.text = text;
            this.budget = budget;
            this.reads = reads;
        }

        @Override public char charAt(int index) {
            if (++reads[0] > budget) {
                throw new MatchBudgetExceeded(budget);
            }
            return text.charAt(index);
        }

        @Override public int length() { return text.length(); }

        @Override public CharSequence subSequence(int start, int end) {
            return new BudgetedChars(text.subSequence(start, end), budget, reads);
        }

        @Override public String toString() { return text.toString(); }
    }

    static final class MatchBudgetExceeded extends RuntimeException {
        MatchBudgetExceeded(long budget) { super("regex read budget of " + budget + " characters exceeded", null, false, false); }
    }

    /** Returns "true", "false" or "budget" and the number of characters read. */
    static String[] run(Pattern pattern, String input, long budget) {
        return run(pattern, input, budget, false);
    }

    static String[] run(Pattern pattern, String input, long budget, boolean find) {
        long[] reads = {0};
        try {
            Matcher m = pattern.matcher(new BudgetedChars(input, budget, reads));
            boolean hit = find ? m.find() : m.matches();
            return new String[] {String.valueOf(hit), String.valueOf(reads[0])};
        } catch (MatchBudgetExceeded e) {
            return new String[] {"budget", String.valueOf(budget)};
        }
    }

    public static void main(String[] args) {
        String[][] patterns = {
            {"memoized-loop", "(a+)+b"},
            {"bounded-loop", "(a+){1,64}b"},
            {"nested-loop", "((a+)+)+b"},
            {"backreference", "(a+)+\\1b"},
            {"bounded-possessive", "(a++){1,64}b"},
            {"flattened", "a+b"},
            {"label-list-bounded", "([a-z0-9]+[-.]?){1,63}@bookstore\\.test"},
            {"label-list-possessive", "([a-z0-9]++[-.]?){1,63}@bookstore\\.test"},
        };
        int[] lengths = {8, 12, 16, 20};
        long budget = 50_000_000L;
        System.out.println("java.version=" + System.getProperty("java.version"));
        System.out.println("pattern,input_length,matched,chars_read");
        for (String[] p : patterns) {
            Pattern pattern = Pattern.compile(p[1]);
            for (int n : lengths) {
                String input = p[0].startsWith("label") ? "a".repeat(n) + "!" : "a".repeat(n) + "c";
                String[] r = run(pattern, input, budget);
                System.out.println(p[0] + "," + input.length() + "," + r[0] + "," + r[1]);
            }
        }
        // find() retries from every start position, so a failing search reads even more.
        System.out.println("method,pattern,input_length,found,chars_read");
        for (String[] p : new String[][] {{"memoized-loop", "(a+)+b"}, {"bounded-loop", "(a+){1,64}b"}}) {
            Pattern pattern = Pattern.compile(p[1]);
            for (int n : lengths) {
                String[] r = run(pattern, "a".repeat(n) + "c", budget, true);
                System.out.println("find," + p[0] + "," + (n + 1) + "," + r[0] + "," + r[1]);
            }
        }
        // A budget turns a runaway match into a bounded, reportable failure.
        Pattern nested = Pattern.compile("(a+){1,64}b");
        String hostile = "a".repeat(40) + "c";
        long t0 = System.nanoTime();
        String[] r = run(nested, hostile, 5_000_000L);
        long ms = (System.nanoTime() - t0) / 1_000_000L;
        System.out.println("budgeted,bounded-loop,length=" + hostile.length() + ",result=" + r[0] + ",chars_read=" + r[1]);
        System.out.println("elapsed_ms_varies=" + ms);
        // A well-behaved input still matches under the same budget.
        String[] ok = run(nested, "a".repeat(40) + "b", 5_000_000L);
        System.out.println("budgeted,bounded-loop,matching_input,result=" + ok[0] + ",chars_read=" + ok[1]);
    }
}
