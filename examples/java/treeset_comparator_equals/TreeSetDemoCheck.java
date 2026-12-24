import java.util.*;

/** Expected-outcome checks for TreeSetDemo. Author: Sandeep Belgavi. Run: java TreeSetDemoCheck.java (JDK 22 or newer). */
public class TreeSetDemoCheck {
    static int n = 0;
    static void check(String name, Object got, Object want) {
        if (!Objects.equals(got, want)) throw new AssertionError(name + ": got " + got + ", want " + want);
        System.out.println("ok " + (++n) + " " + name);
    }

    public static void main(String[] args) {
        Map<String, Object> r = TreeSetDemo.measure();
        check("HashSet keeps all five books", r.get("hashSetSize"), 5);
        check("TreeSet by pages drops the second book with 320 pages", r.get("treeSetByPages"), List.of("978-0-0002", "978-0-0001", "978-0-0005", "978-0-0004"));
        check("contains finds a book that was never added", r.get("containsUnrelatedBookAt320"), true);
        check("remove(Kitchen Science) reports success", r.get("removeKitchenScience"), true);
        check("and removed Atlas of Rivers instead", r.get("afterRemove"), List.of("978-0-0002", "978-0-0005", "978-0-0004"));
        check("TreeMap merge counts two books under the first key", r.get("treeMapStock"), List.of("978-0-0002=1", "978-0-0001=2", "978-0-0005=1", "978-0-0004=1"));
        check("groupingBy into a TreeMap has four keys", r.get("groupingByKeys"), 4);
        check("toCollection into a TreeSet has four books", r.get("toCollectionSize"), 4);
        check("HashSet.equals(TreeSet) is false", r.get("hashEqualsTree"), false);
        check("TreeSet.equals(HashSet) is true for the same pair", r.get("treeEqualsHash"), true);
        check("tie-break on ISBN keeps all five", r.get("treeSetFixed"), List.of("978-0-0002", "978-0-0001", "978-0-0003", "978-0-0005", "978-0-0004"));
        check("and contains no longer matches by pages alone", r.get("fixedContainsUnrelated"), false);
        check("the audit finds the one inconsistent pair", r.get("inconsistentPairsByPages"), List.of(List.of("978-0-0001", "978-0-0003")));
        check("and none after the fix", r.get("inconsistentPairsFixed"), 0);
        check("case-insensitive names keep the first spelling", r.get("caseInsensitiveNames"), List.of("Geetha", "Jenya"));
        System.out.println("all " + n + " passed on Java " + r.get("javaVersion"));
    }
}
