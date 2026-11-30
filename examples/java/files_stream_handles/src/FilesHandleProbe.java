import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.file.*;
import java.util.List;
import java.util.stream.Collectors;
import java.util.stream.Stream;

/** Measures when Files.lines/list/walk release their handles. Author: Sandeep Belgavi. Synthetic files only. */
public class FilesHandleProbe {
    static String tryDelete(Path p) {
        try { Files.delete(p); return "deleted"; }
        catch (IOException e) { return e.getClass().getSimpleName(); }
    }

    static Path fresh(Path dir, String name) throws IOException {
        Path f = dir.resolve(name);
        Files.writeString(f, "CASE-3101,refund,640\nCASE-3102,return,0\nCASE-3103,refund,1250\n");
        return f;
    }

    public static void main(String[] args) throws Exception {
        System.out.println("java " + System.getProperty("java.version") + " on " + System.getProperty("os.name"));
        Path dir = Files.createTempDirectory("handles");

        // 1. Files.lines consumed fully by a terminal operation but never closed.
        Path a = fresh(dir, "a.csv");
        long n = Files.lines(a).filter(l -> l.contains("refund")).count();
        System.out.println("1 lines().count() without close: count=" + n + ", delete -> " + tryDelete(a));

        // 2. Same with try-with-resources.
        Path b = fresh(dir, "b.csv");
        try (Stream<String> s = Files.lines(b)) { n = s.filter(l -> l.contains("refund")).count(); }
        System.out.println("2 lines() in try-with-resources: count=" + n + ", delete -> " + tryDelete(b));

        // 3. Files.readAllLines reads eagerly and closes.
        Path c = fresh(dir, "c.csv");
        List<String> all = Files.readAllLines(c);
        System.out.println("3 readAllLines: size=" + all.size() + ", delete -> " + tryDelete(c));

        // 4. Files.list without close holds the directory open.
        Path sub = Files.createDirectory(dir.resolve("inbox"));
        fresh(sub, "x.csv");
        long entries = Files.list(sub).count();
        Files.delete(sub.resolve("x.csv"));
        System.out.println("4 list().count() without close: entries=" + entries + ", delete dir -> " + tryDelete(sub));

        // 5. Files.list closed.
        Path sub2 = Files.createDirectory(dir.resolve("inbox2"));
        fresh(sub2, "y.csv");
        try (Stream<Path> s = Files.list(sub2)) { entries = s.count(); }
        Files.delete(sub2.resolve("y.csv"));
        System.out.println("5 list() in try-with-resources: entries=" + entries + ", delete dir -> " + tryDelete(sub2));

        // 6. Exception inside the pipeline: is the handle released?
        Path d = fresh(dir, "d.csv");
        try (Stream<String> s = Files.lines(d)) {
            s.map(l -> { if (l.contains("CASE-3102")) throw new IllegalStateException("bad row"); return l; }).count();
        } catch (IllegalStateException e) { System.out.println("6 exception in pipeline: " + e.getMessage()); }
        System.out.println("6 after exception with try-with-resources, delete -> " + tryDelete(d));

        // 7. Files.walk returned to a caller that collects but never closes.
        Path tree = Files.createDirectories(dir.resolve("tree/2026/11"));
        fresh(tree, "z.csv");
        List<Path> found = Files.walk(dir.resolve("tree")).filter(Files::isRegularFile).collect(Collectors.toList());
        Files.delete(tree.resolve("z.csv"));
        System.out.println("7 walk() collected without close: files=" + found.size() + ", delete leaf dir -> " + tryDelete(tree));
        System.gc(); Thread.sleep(200);
        System.out.println("7 after System.gc(), delete leaf dir -> " + tryDelete(tree));
    }
}
