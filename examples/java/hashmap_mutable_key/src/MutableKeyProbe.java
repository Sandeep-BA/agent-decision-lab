// Author: Sandeep Belgavi. What happens to HashMap, HashSet and TreeMap when a key changes after insertion.
// Synthetic book-order keys. No dependencies; compile with --release 17 or newer.
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import java.util.TreeMap;

public class MutableKeyProbe {

    /** A mutable key: equals and hashCode read both fields. */
    static final class OrderKey {
        String customer;
        int orderNo;

        OrderKey(String customer, int orderNo) { this.customer = customer; this.orderNo = orderNo; }

        @Override public boolean equals(Object o) {
            return o instanceof OrderKey k && k.orderNo == orderNo && k.customer.equals(customer);
        }

        @Override public int hashCode() { return Objects.hash(customer, orderNo); }

        @Override public String toString() { return customer + "#" + orderNo; }
    }

    /** A record whose component is a mutable list: its hashCode follows the list contents. */
    record Basket(List<String> isbns) { }

    /** The fix: copy the list into an unmodifiable one in the canonical constructor. */
    record FrozenBasket(List<String> isbns) {
        FrozenBasket { isbns = List.copyOf(isbns); }
    }

    static void line(String name, Object value) { System.out.println(name + " | " + value); }

    /** Count entries that iteration shows but a lookup with their own key does not return. */
    static <K, V> int unreachableKeys(Map<K, V> map) {
        int lost = 0;
        for (Map.Entry<K, V> e : new ArrayList<>(map.entrySet()))
            if (!map.containsKey(e.getKey()) || map.get(e.getKey()) != e.getValue()) lost++;
        return lost;
    }

    public static void main(String[] args) {
        line("os", System.getProperty("os.name").startsWith("Windows") ? "Windows" : System.getProperty("os.name"));
        line("java.version", System.getProperty("java.version"));

        // 1. Mutate a HashMap key after put.
        Map<OrderKey, String> status = new HashMap<>();
        OrderKey key = new OrderKey("Jenya", 1001);
        status.put(key, "pending");
        key.orderNo = 1002;
        line("hashmap.get(same instance after mutation)", status.get(key));
        line("hashmap.containsKey(same instance)", status.containsKey(key));
        line("hashmap.get(new key with old values)", status.get(new OrderKey("Jenya", 1001)));
        line("hashmap.get(new key with new values)", status.get(new OrderKey("Jenya", 1002)));
        line("hashmap.size", status.size());
        line("hashmap.iteration", status);
        line("hashmap.unreachable entries", unreachableKeys(status));
        line("hashmap.remove(same instance)", status.remove(key));
        line("hashmap.size after remove", status.size());

        // 2. Put again with the mutated instance: a second entry for the same object.
        status.put(key, "shipped");
        line("hashmap.size after second put", status.size());
        int sameObject = 0;
        for (OrderKey k : status.keySet()) if (k == key) sameObject++;
        line("hashmap.entries whose key is the same object", sameObject);

        // 3. Undo the mutation: the first entry is reachable again; the second one is now lost.
        key.orderNo = 1001;
        line("hashmap.get after reverting", status.get(key));
        line("hashmap.unreachable entries after reverting", unreachableKeys(status));

        // 4. HashSet: two equal elements.
        Set<OrderKey> seen = new HashSet<>();
        OrderKey a = new OrderKey("Geetha", 2001);
        seen.add(a);
        a.orderNo = 2002;
        boolean added = seen.add(new OrderKey("Geetha", 2002));
        line("hashset.add(equal key after mutation)", added);
        line("hashset.size", seen.size());
        List<OrderKey> elems = new ArrayList<>(seen);
        line("hashset.elements equal to each other", elems.get(0).equals(elems.get(1)));
        line("hashset.contains(mutated instance)", seen.contains(a));

        // 5. TreeMap ordered by order number: mutating a key breaks the search path.
        Map<OrderKey, String> byNumber = new TreeMap<>(Comparator.comparingInt((OrderKey k) -> k.orderNo));
        OrderKey t10 = new OrderKey("Tanishka", 10), t20 = new OrderKey("Tanishka", 20), t30 = new OrderKey("Tanishka", 30);
        byNumber.put(t10, "a"); byNumber.put(t20, "b"); byNumber.put(t30, "c");
        t20.orderNo = 35;
        line("treemap.iteration order", byNumber.keySet());
        line("treemap.get(order 35)", byNumber.get(new OrderKey("x", 35)));
        line("treemap.get(order 30)", byNumber.get(new OrderKey("x", 30)));
        line("treemap.unreachable entries", unreachableKeys(byNumber));

        // 6. A record with a mutable list component.
        List<String> isbns = new ArrayList<>(List.of("978-0-00-000001-1"));
        Map<Basket, Integer> baskets = new HashMap<>();
        Basket basket = new Basket(isbns);
        baskets.put(basket, 1);
        isbns.add("978-0-00-000002-8");
        line("record.get after the list changed", baskets.get(basket));
        line("record.unreachable entries", unreachableKeys(baskets));

        // 7. The fix: an unmodifiable copy inside the record.
        List<String> source = new ArrayList<>(List.of("978-0-00-000001-1"));
        FrozenBasket frozen = new FrozenBasket(source);
        Map<FrozenBasket, Integer> safe = new HashMap<>();
        safe.put(frozen, 1);
        source.add("978-0-00-000002-8");
        String attempt;
        try {
            frozen.isbns().add("x");
            attempt = "added";
        } catch (UnsupportedOperationException e) {
            attempt = "UnsupportedOperationException";
        }
        line("frozen.get after the caller list changed", safe.get(frozen));
        line("frozen.isbns().add", attempt);
        line("frozen.unreachable entries", unreachableKeys(safe));

        // 8. Safe update of a key: remove, change, put back.
        Map<OrderKey, String> fixed = new HashMap<>();
        OrderKey k = new OrderKey("Dinky", 3001);
        fixed.put(k, "pending");
        String value = fixed.remove(k);
        k.orderNo = 3002;
        fixed.put(k, value);
        line("remove-mutate-put.get", fixed.get(new OrderKey("Dinky", 3002)));
        line("remove-mutate-put.unreachable entries", unreachableKeys(fixed));
    }
}
