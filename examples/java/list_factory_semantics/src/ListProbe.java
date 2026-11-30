// Author: Sandeep Belgavi. Prints what each JDK list factory allows; synthetic book-store data.
import java.util.*;
import java.util.function.*;
import java.util.stream.*;

public class ListProbe {
    static String attempt(Runnable r) {
        try { r.run(); return "ok"; }
        catch (RuntimeException e) { return e.getClass().getSimpleName(); }
    }

    static void row(String name, Supplier<List<String>> make) {
        String add = attempt(() -> make.get().add("ISBN-5"));
        String remove = attempt(() -> make.get().remove(0));
        String set = attempt(() -> make.get().set(0, "ISBN-9"));
        String sort = attempt(() -> make.get().sort(Comparator.reverseOrder()));
        String setNull = attempt(() -> make.get().set(0, null));
        String containsNull = attempt(() -> make.get().contains(null));
        System.out.printf("%-34s add=%s remove=%s set=%s sort=%s set(null)=%s contains(null)=%s%n",
                name, add, remove, set, sort, setNull, containsNull);
    }

    public static void main(String[] args) {
        System.out.println("java.version=" + System.getProperty("java.version"));
        row("Arrays.asList(array)", () -> Arrays.asList(new String[] {"ISBN-3", "ISBN-1", "ISBN-2"}));
        row("List.of(...)", () -> List.of("ISBN-3", "ISBN-1", "ISBN-2"));
        row("List.copyOf(arrayList)", () -> List.copyOf(new ArrayList<>(List.of("ISBN-3", "ISBN-1", "ISBN-2"))));
        row("Collections.unmodifiableList", () -> Collections.unmodifiableList(new ArrayList<>(List.of("ISBN-3", "ISBN-1", "ISBN-2"))));
        row("Stream.toList()", () -> Stream.of("ISBN-3", "ISBN-1", "ISBN-2").toList());
        row("Collectors.toList()", () -> Stream.of("ISBN-3", "ISBN-1", "ISBN-2").collect(Collectors.toList()));
        row("new ArrayList<>(Arrays.asList)", () -> new ArrayList<>(Arrays.asList("ISBN-3", "ISBN-1", "ISBN-2")));

        // Views: which ones see later changes to their source?
        String[] shelf = {"ISBN-3", "ISBN-1", "ISBN-2"};
        List<String> view = Arrays.asList(shelf);
        view.set(0, "ISBN-7");
        System.out.println("asList.set writes the array: shelf[0]=" + shelf[0]);
        shelf[1] = "ISBN-8";
        System.out.println("array write shows in the list: view.get(1)=" + view.get(1));
        Collections.sort(view);
        System.out.println("sorting the view sorts the array: " + Arrays.toString(shelf));

        List<String> backing = new ArrayList<>(List.of("ISBN-3", "ISBN-1"));
        List<String> unmod = Collections.unmodifiableList(backing);
        List<String> copy = List.copyOf(backing);
        backing.add("ISBN-4");
        System.out.println("after backing.add: unmodifiableList.size=" + unmod.size() + " copyOf.size=" + copy.size());
        System.out.println("List.copyOf(List.of) returns the same instance: " + (List.copyOf(copy) == copy));

        // Nulls at construction time
        System.out.println("List.of(null) -> " + attempt(() -> List.of("ISBN-1", null)));
        System.out.println("List.copyOf(with null) -> " + attempt(() -> List.copyOf(Arrays.asList("ISBN-1", null))));
        System.out.println("Stream.toList with null -> " + attempt(() -> Stream.of("ISBN-1", null).toList().size()));
        System.out.println("List.of(..).contains(null) -> " + attempt(() -> List.of("ISBN-1").contains(null)));
        System.out.println("List.of(..).indexOf(null) -> " + attempt(() -> List.of("ISBN-1").indexOf(null)));

        // The primitive-array trap
        int[] qty = {4, 1, 2};
        System.out.println("Arrays.asList(int[]).size=" + Arrays.asList(qty).size());
        System.out.println("Arrays.stream(int[]).boxed().toList()=" + Arrays.stream(qty).boxed().toList());

        // Removing through an iterator on a fixed-size list
        List<String> fixed = Arrays.asList("ISBN-1", "ISBN-2");
        System.out.println("removeIf on asList -> " + attempt(() -> fixed.removeIf(s -> s.endsWith("1"))));
        System.out.println("removeIf matching nothing -> " + attempt(() -> fixed.removeIf(s -> s.endsWith("9"))));
    }
}
