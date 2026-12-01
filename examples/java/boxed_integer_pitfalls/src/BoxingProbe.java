// Author: Sandeep Belgavi. Original probe: boxed-number pitfalls with synthetic Belgavi's Book Store order ids.
// Prints one line per check; run.sh compares the output with recorded-jdk23.txt.
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;

public class BoxingProbe {
    static Integer quantity(int n) { return n; }            // autoboxing calls Integer.valueOf(n)

    public static void main(String[] args) {
        System.out.println("java.version=" + System.getProperty("java.version"));

        // 1. == compares references. valueOf caches -128..127 by default, so small values look equal.
        for (int v : new int[] {100, 127, 128, 1000, -128, -129}) {
            Integer a = quantity(v), b = quantity(v);
            System.out.println("eq " + v + " ==:" + (a == b) + " equals:" + a.equals(b));
        }
        Long l1 = 127L, l2 = 127L, l3 = 128L, l4 = 128L;
        System.out.println("Long 127 ==:" + (l1 == l2) + " Long 128 ==:" + (l3 == l4));

        // 2. A Map<Long, V> looked up with an int: get(Object) boxes the int to Integer, which never equals a Long.
        Map<Long, String> titlesByOrder = new HashMap<>();
        titlesByOrder.put(1201L, "Atlas of Rivers");
        int orderId = 1201;
        System.out.println("map get(int):" + titlesByOrder.get(orderId) + " get((long) id):" + titlesByOrder.get((long) orderId)
                + " containsKey(int):" + titlesByOrder.containsKey(orderId));
        System.out.println("Integer(1201).equals(Long(1201)):" + Integer.valueOf(1201).equals(Long.valueOf(1201)));

        // 3. List<Integer>.remove(int) removes by index; remove(Integer) removes the value.
        List<Integer> quantities = new ArrayList<>(List.of(1, 5, 3));
        quantities.remove(1);                              // index 1, which holds 5
        System.out.println("after remove(1):" + quantities);
        quantities = new ArrayList<>(List.of(1, 5, 3));
        quantities.remove(Integer.valueOf(1));             // the value 1
        System.out.println("after remove(Integer.valueOf(1)):" + quantities);
        quantities = new ArrayList<>(List.of(1, 5, 3));
        try {
            quantities.remove(3);                          // there is no index 3
        } catch (IndexOutOfBoundsException e) {
            System.out.println("remove(3) on [1, 5, 3]:" + e.getClass().getSimpleName());
        }

        // 4. Unboxing null throws, including in a ternary that mixes int and Integer.
        Map<String, Integer> stock = new HashMap<>();
        try {
            int onHand = stock.get("BB-ISBN-0001");
            System.out.println("unboxed:" + onHand);
        } catch (NullPointerException e) {
            System.out.println("unbox missing key:NullPointerException");
        }
        boolean useDefault = false;
        try {
            Integer q = useDefault ? 0 : stock.get("BB-ISBN-0001");   // int operand forces unboxing of the Integer
            System.out.println("ternary:" + q);
        } catch (NullPointerException e) {
            System.out.println("ternary int/Integer:NullPointerException");
        }

        // 5. Comparing two Integer counts with == inside a comparator: wrong beyond the cache.
        Integer soldA = 1000, soldB = 1000;
        System.out.println("comparator-style ==:" + (soldA == soldB) + " Integer.compare:" + Integer.compare(soldA, soldB)
                + " Objects.equals:" + Objects.equals(soldA, soldB));
    }
}
