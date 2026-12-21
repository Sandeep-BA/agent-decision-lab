/*
 * Author: Sandeep Belgavi. Original teaching example for aicassindra.com.
 *
 * Binds request-style parameters with nested property paths through Spring's DataBinder and
 * WebDataBinder, and prints what each version does with a path of a given depth: bound, silently
 * ignored, or rejected. Synthetic help-desk data only; no server, network or database.
 *
 * Run (single-file source launcher, JDK 17+):
 *   java -cp "lib-7.1.1/*" BindingDepth.java
 */
import java.lang.reflect.Method;
import java.util.ArrayList;
import java.util.List;

import org.springframework.beans.MutablePropertyValues;
import org.springframework.core.SpringVersion;
import org.springframework.validation.DataBinder;
import org.springframework.web.bind.WebDataBinder;

public class BindingDepth {

    /** A self-referencing type: every level of a path such as next.next.note creates one object. */
    public static class Node {
        private Node next;
        private String note;
        public Node getNext() { return next; }
        public void setNext(Node next) { this.next = next; }
        public String getNote() { return note; }
        public void setNote(String note) { this.note = note; }
    }

    /** A help-desk case with a realistic five-level path: case.customer.address.country.region.name. */
    public static class HelpDeskCase {
        private Customer customer;
        public Customer getCustomer() { return customer; }
        public void setCustomer(Customer customer) { this.customer = customer; }
    }
    public static class Customer {
        private Address address;
        public Address getAddress() { return address; }
        public void setAddress(Address address) { this.address = address; }
    }
    public static class Address {
        private Country country;
        public Country getCountry() { return country; }
        public void setCountry(Country country) { this.country = country; }
    }
    public static class Country {
        private Region region;
        public Region getRegion() { return region; }
        public void setRegion(Region region) { this.region = region; }
    }
    public static class Region {
        private String name;
        public String getName() { return name; }
        public void setName(String name) { this.name = name; }
    }

    static String path(int dots) {
        return "next.".repeat(dots) + "note";
    }

    static int depthOf(Node n) {
        int d = 0;
        while (n.getNext() != null) { n = n.getNext(); d++; }
        return n.getNote() == null ? -1 : d;
    }

    /** Bind one path; report bound, ignored or the exception class. */
    static String bind(DataBinder binder, String name, Object value, java.util.function.Supplier<String> check) {
        try {
            binder.bind(new MutablePropertyValues(java.util.Map.of(name, value)));
            String got = check.get();
            return got == null ? "ignored" : "bound " + got;
        } catch (RuntimeException e) {
            return "rejected " + e.getClass().getSimpleName();
        }
    }

    static Integer maxDepth(DataBinder b) {
        try {
            Method m = DataBinder.class.getMethod("getMaxNestedPathDepth");
            return (Integer) m.invoke(b);
        } catch (ReflectiveOperationException e) {
            return null;
        }
    }

    public static List<String> run() {
        List<String> out = new ArrayList<>();
        out.add("spring " + SpringVersion.getVersion() + ", java " + System.getProperty("java.version"));
        out.add("default maxNestedPathDepth: DataBinder " + maxDepth(new DataBinder(new Node()))
                + ", WebDataBinder " + maxDepth(new WebDataBinder(new Node())));
        for (int dots : new int[] {2, 5, 6, 100, 101}) {
            Node a = new Node();
            Node b = new Node();
            String plain = bind(new DataBinder(a), path(dots), "x", () -> depthOf(a) < 0 ? null : "depth " + depthOf(a));
            String web = bind(new WebDataBinder(b), path(dots), "x", () -> depthOf(b) < 0 ? null : "depth " + depthOf(b));
            out.add(String.format("path with %3d dots: DataBinder %-26s WebDataBinder %s", dots, plain, web));
        }
        HelpDeskCase c = new HelpDeskCase();
        String five = bind(new WebDataBinder(c), "customer.address.country.region.name", "South",
                () -> c.getCustomer() == null ? null : c.getCustomer().getAddress().getCountry().getRegion().getName());
        out.add("help-desk path with 4 dots on WebDataBinder: " + five);
        WebDataBinder raised = new WebDataBinder(new Node());
        try {
            DataBinder.class.getMethod("setMaxNestedPathDepth", int.class).invoke(raised, 10);
            Node n = (Node) raised.getTarget();
            out.add("WebDataBinder with limit 10, 6 dots: " + bind(raised, path(6), "x", () -> depthOf(n) < 0 ? null : "depth " + depthOf(n)));
        } catch (ReflectiveOperationException e) {
            out.add("setMaxNestedPathDepth not available");
        }
        return out;
    }

    /** Expected outcomes per version; exits 1 on the first mismatch. */
    static void check(List<String> out) {
        boolean v711 = SpringVersion.getVersion().compareTo("7.1.1") >= 0;
        String[][] want = v711 ? new String[][] {
            {"default maxNestedPathDepth", "DataBinder 100, WebDataBinder 5"},
            {"  5 dots", "WebDataBinder bound depth 5"},
            {"  6 dots", "DataBinder bound depth 6"},
            {"  6 dots", "WebDataBinder rejected PropertyPathDepthExceededException"},
            {"101 dots", "DataBinder rejected PropertyPathDepthExceededException"},
            {"help-desk", "bound South"},
            {"limit 10", "bound depth 6"},
        } : new String[][] {
            {"default maxNestedPathDepth", "DataBinder 100, WebDataBinder 100"},
            {"  6 dots", "WebDataBinder bound depth 6"},
            {"100 dots", "WebDataBinder bound depth 100"},
            {"101 dots", "DataBinder ignored"},
            {"101 dots", "WebDataBinder ignored"},
            {"help-desk", "bound South"},
        };
        int n = 0;
        for (String[] w : want) {
            boolean ok = out.stream().anyMatch(l -> l.contains(w[0]) && l.contains(w[1]));
            if (!ok) { System.out.println("FAIL: " + w[0] + " -> " + w[1]); System.exit(1); }
            n++;
        }
        System.out.println(n + " checks passed on spring " + SpringVersion.getVersion());
    }

    public static void main(String[] args) {
        List<String> out = run();
        if (args.length > 0 && args[0].equals("--check")) { check(out); return; }
        out.forEach(System.out::println);
    }
}
