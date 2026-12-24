import java.util.*;
import java.util.stream.*;

/**
 * Sorted collections with a comparator that is inconsistent with equals, on synthetic
 * Belgavi's Book Store books. Author: Sandeep Belgavi. Run: java TreeSetDemo.java (JDK 22 or newer).
 */
public class TreeSetDemo {
    record Book(String isbn, String title, int pages) {}

    static final List<Book> BOOKS = List.of(
        new Book("978-0-0001", "Atlas of Rivers", 320),
        new Book("978-0-0002", "Garden Poems", 96),
        new Book("978-0-0003", "Kitchen Science", 320),
        new Book("978-0-0004", "Night Sky Guide", 412),
        new Book("978-0-0005", "Atlas of Rivers", 356));
    static final Comparator<Book> BY_PAGES = Comparator.comparingInt(Book::pages);
    /** The fix: break ties on the field that defines identity, so compare == 0 exactly when equals. */
    static final Comparator<Book> BY_PAGES_THEN_ISBN = BY_PAGES.thenComparing(Book::isbn).thenComparing(Book::title);

    /** Pairs in the sample that the comparator calls equal but equals() does not: the audit for any comparator. */
    static <T> List<List<T>> inconsistentPairs(Comparator<? super T> c, List<T> sample) {
        List<List<T>> out = new ArrayList<>();
        for (int i = 0; i < sample.size(); i++)
            for (int j = i + 1; j < sample.size(); j++) {
                T a = sample.get(i), b = sample.get(j);
                if ((c.compare(a, b) == 0) != a.equals(b)) out.add(List.of(a, b));
            }
        return out;
    }

    static List<String> isbns(Collection<Book> c) { return c.stream().map(Book::isbn).toList(); }

    static Map<String, Object> measure() {
        Map<String, Object> r = new LinkedHashMap<>();
        TreeSet<Book> byPages = new TreeSet<>(BY_PAGES);
        byPages.addAll(BOOKS);
        r.put("hashSetSize", new HashSet<>(BOOKS).size());
        r.put("treeSetByPages", isbns(byPages));
        r.put("containsUnrelatedBookAt320", byPages.contains(new Book("978-9-9999", "Unrelated", 320)));
        r.put("removeKitchenScience", byPages.remove(BOOKS.get(2)));
        r.put("afterRemove", isbns(byPages));
        TreeMap<Book, Integer> stock = new TreeMap<>(BY_PAGES);
        for (Book b : BOOKS) stock.merge(b, 1, Integer::sum);
        r.put("treeMapStock", stock.entrySet().stream().map(e -> e.getKey().isbn() + "=" + e.getValue()).toList());
        r.put("groupingByKeys", BOOKS.stream().collect(Collectors.groupingBy(b -> b, () -> new TreeMap<>(BY_PAGES), Collectors.counting())).size());
        r.put("toCollectionSize", BOOKS.stream().collect(Collectors.toCollection(() -> new TreeSet<>(BY_PAGES))).size());
        // Same size, different members: equals is not symmetric any more.
        Set<Book> hash = new HashSet<>(List.of(BOOKS.get(0)));
        Set<Book> tree = new TreeSet<>(BY_PAGES);
        tree.add(BOOKS.get(2));
        r.put("hashEqualsTree", hash.equals(tree));
        r.put("treeEqualsHash", tree.equals(hash));
        TreeSet<Book> fixed = new TreeSet<>(BY_PAGES_THEN_ISBN);
        fixed.addAll(BOOKS);
        r.put("treeSetFixed", isbns(fixed));
        r.put("fixedContainsUnrelated", fixed.contains(new Book("978-9-9999", "Unrelated", 320)));
        r.put("inconsistentPairsByPages", inconsistentPairs(BY_PAGES, BOOKS).stream().map(TreeSetDemo::isbns).toList());
        r.put("inconsistentPairsFixed", inconsistentPairs(BY_PAGES_THEN_ISBN, BOOKS).size());
        TreeSet<String> names = new TreeSet<>(String.CASE_INSENSITIVE_ORDER);
        names.addAll(List.of("Geetha", "geetha", "GEETHA", "Jenya"));
        r.put("caseInsensitiveNames", List.copyOf(names));
        r.put("javaVersion", System.getProperty("java.version"));
        return r;
    }

    public static void main(String[] args) {
        measure().forEach((k, v) -> System.out.println(k + " = " + v));
    }
}
