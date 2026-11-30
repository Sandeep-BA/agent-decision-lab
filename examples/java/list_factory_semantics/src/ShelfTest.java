// Author: Sandeep Belgavi. Checks for the guide's Shelf class: defensive copies and honest return types.
import java.util.*;

public class ShelfTest {
    /** A reading list for a help-desk case. The guide's recommended shape. */
    static final class Shelf {
        private final List<String> isbns;

        Shelf(Collection<String> isbns) {
            // Copy once at the boundary; rejects nulls early with a clear stack trace.
            this.isbns = List.copyOf(isbns);
        }

        List<String> isbns() { return isbns; }           // already unmodifiable, no copy per call

        Shelf with(String isbn) {                          // changes produce a new value
            List<String> next = new ArrayList<>(isbns);
            next.add(Objects.requireNonNull(isbn, "isbn"));
            return new Shelf(next);
        }
    }

    /** The bug the guide starts from: a fixed-size view returned to callers who expect to append. */
    static List<String> legacyReadingList(String[] fromCatalog) {
        return Arrays.asList(fromCatalog);
    }

    static int failures = 0;

    static void check(String name, boolean ok) {
        System.out.println((ok ? "PASS " : "FAIL ") + name);
        if (!ok) failures++;
    }

    static boolean throwsType(Class<? extends RuntimeException> type, Runnable r) {
        try { r.run(); return false; } catch (RuntimeException e) { return type.isInstance(e); }
    }

    public static void main(String[] args) {
        String[] catalog = {"ISBN-3", "ISBN-1"};
        List<String> legacy = legacyReadingList(catalog);
        check("legacy list cannot grow", throwsType(UnsupportedOperationException.class, () -> legacy.add("ISBN-4")));
        legacy.set(0, "ISBN-9");
        check("legacy set wrote through to the catalog array", catalog[0].equals("ISBN-9"));

        List<String> source = new ArrayList<>(List.of("ISBN-3", "ISBN-1"));
        Shelf shelf = new Shelf(source);
        source.add("ISBN-4");
        check("shelf is not affected by later changes to its source", shelf.isbns().size() == 2);
        check("shelf contents cannot be changed by callers", throwsType(UnsupportedOperationException.class, () -> shelf.isbns().set(0, "x")));
        check("isbns() returns the same instance each call (no per-call copy)", shelf.isbns() == shelf.isbns());
        check("null is rejected at construction", throwsType(NullPointerException.class, () -> new Shelf(Arrays.asList("ISBN-1", null))));
        Shelf more = shelf.with("ISBN-5");
        check("with() returns a new value and leaves the old one", more.isbns().size() == 3 && shelf.isbns().size() == 2);
        check("contains(null) on the copy throws, so test with a null-safe helper",
              throwsType(NullPointerException.class, () -> shelf.isbns().contains(null)));
        if (failures > 0) {
            System.out.println(failures + " check(s) failed");
            System.exit(1);
        }
        System.out.println("all checks passed");
    }
}
