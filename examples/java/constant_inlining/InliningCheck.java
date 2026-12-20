import java.io.*;
import java.lang.reflect.Modifier;
import java.nio.file.*;
import java.util.*;
import javax.tools.ToolProvider;

// Compile an app against version 1, run it with version 2, then compare the two JARs' constants.
// Author: Sandeep Belgavi. usage: java InliningCheck.java   (JDK 17 or later, no dependencies)
public class InliningCheck {
    static final Path OUT = Path.of("out");

    public static void main(String[] args) throws Exception {
        Path v1 = compile("lib/v1", "v1", null), v2 = compile("lib/v2", "v2", null);
        Path app = compile("app", "app", v1);
        System.out.println("java " + Runtime.version().feature());
        print("compiled with v1, run with v1", run(app, v1));
        List<String> stale = run(app, v2);
        print("compiled with v1, run with v2 (only the JAR was replaced)", stale);
        List<String> fresh = run(compile("app", "app2", v2), v2);
        print("compiled with v2, run with v2", fresh);
        List<String> changed = changedConstants(v1, v2);
        System.out.println("constants whose value differs between v1 and v2: " + changed);

        check(stale.equals(List.of("constant   30", "text       Return within 30 days", "boxed      14",
                "from call  14", "method     14", "20 days    accept")), "stale values");
        check(fresh.equals(List.of("constant   14", "text       Return within 14 days", "boxed      14",
                "from call  14", "method     14", "20 days    refuse")), "fresh values");
        check(changed.equals(List.of("shop.ReturnRules.NOTICE", "shop.ReturnRules.WINDOW_DAYS")), "detector");
        check(changedConstants(v1, v1).isEmpty(), "same JAR twice");
        check(!mentions(app, "shop/ReturnRules", "WINDOW_DAYS") && mentions(app, "shop/ReturnRules", "BOXED_DAYS"),
                "the class file names BOXED_DAYS but not WINDOW_DAYS");
        System.out.println("5 checks passed");
    }

    /** Public static final fields that the compiler copies: javac writes a ConstantValue attribute for them. */
    static List<String> changedConstants(Path before, Path after) throws Exception {
        Map<String, String> a = constants(before), b = constants(after);
        List<String> out = new ArrayList<>();
        for (String k : new TreeSet<>(a.keySet())) if (!a.get(k).equals(b.getOrDefault(k, "<gone>"))) out.add(k);
        return out;
    }

    static Map<String, String> constants(Path root) throws Exception {
        Map<String, String> found = new TreeMap<>();
        try (var files = Files.walk(root)) {
            for (Path f : files.filter(p -> p.toString().endsWith(".class")).toList()) ClassReader.read(f, found);
        }
        return found;
    }

    /** Just enough of the class file format (JVMS 4) to list fields that carry ConstantValue. */
    static final class ClassReader {
        static void read(Path file, Map<String, String> found) throws IOException {
            try (var in = new DataInputStream(new BufferedInputStream(Files.newInputStream(file)))) {
                in.readInt(); in.readInt();                                   // magic, version
                Object[] pool = pool(in);
                in.readUnsignedShort();                                       // access flags
                String owner = ((String) pool[(Integer) pool[in.readUnsignedShort()]]).replace('/', '.');
                in.readUnsignedShort();
                for (int n = in.readUnsignedShort(); n > 0; n--) in.readUnsignedShort();   // interfaces
                for (int n = in.readUnsignedShort(); n > 0; n--) {                         // fields
                    int flags = in.readUnsignedShort();
                    String name = (String) pool[in.readUnsignedShort()];
                    in.readUnsignedShort();
                    for (int k = in.readUnsignedShort(); k > 0; k--) {
                        String attribute = (String) pool[in.readUnsignedShort()];
                        int length = in.readInt();
                        if (attribute.equals("ConstantValue") && !Modifier.isPrivate(flags)) {
                            Object value = pool[in.readUnsignedShort()];
                            found.put(owner + "." + name, String.valueOf(value));
                        } else in.skipBytes(length);
                    }
                }
            }
        }

        static Object[] pool(DataInputStream in) throws IOException {
            int count = in.readUnsignedShort();
            Object[] pool = new Object[count];
            List<Integer> strings = new ArrayList<>();
            for (int i = 1; i < count; i++) {
                int tag = in.readUnsignedByte();
                switch (tag) {
                    case 1 -> pool[i] = in.readUTF();
                    case 3 -> pool[i] = in.readInt();
                    case 4 -> pool[i] = in.readFloat();
                    case 5 -> { pool[i] = in.readLong(); i++; }
                    case 6 -> { pool[i] = in.readDouble(); i++; }
                    case 7, 16, 19, 20 -> pool[i] = in.readUnsignedShort();
                    case 8 -> { pool[i] = in.readUnsignedShort(); strings.add(i); }
                    case 15 -> { in.readUnsignedByte(); in.readUnsignedShort(); }
                    case 9, 10, 11, 12, 17, 18 -> in.readInt();
                    default -> throw new IOException("constant pool tag " + tag);
                }
            }
            for (int i : strings) pool[i] = pool[(Integer) pool[i]];          // String constants: follow to the text
            return pool;
        }
    }

    static boolean mentions(Path root, String owner, String text) throws IOException {
        try (var files = Files.walk(root)) {
            for (Path f : files.filter(p -> p.toString().endsWith(".class")).toList()) {
                String raw = new String(Files.readAllBytes(f), "ISO-8859-1");
                if (raw.contains(owner) && raw.contains(text)) return true;
            }
        }
        return false;
    }

    static Path compile(String source, String name, Path classpath) throws IOException {
        Path out = OUT.resolve(name);
        Files.createDirectories(out);
        List<String> args = new ArrayList<>(List.of("-Xlint:-options", "-d", out.toString()));
        if (classpath != null) args.addAll(List.of("-cp", classpath.toString()));
        try (var files = Files.walk(Path.of(source))) {
            files.filter(p -> p.toString().endsWith(".java")).forEach(p -> args.add(p.toString()));
        }
        check(ToolProvider.getSystemJavaCompiler().run(null, null, null, args.toArray(String[]::new)) == 0, "javac " + source);
        return out;
    }

    static List<String> run(Path app, Path lib) throws Exception {
        String java = Path.of(System.getProperty("java.home"), "bin", "java").toString();
        Process p = new ProcessBuilder(java, "-cp", app + File.pathSeparator + lib, "shop.help.Desk").redirectErrorStream(true).start();
        List<String> lines = new String(p.getInputStream().readAllBytes()).lines().toList();
        check(p.waitFor() == 0, "app exit code: " + lines);
        return lines;
    }

    static void print(String title, List<String> lines) {
        System.out.println(title);
        lines.forEach(l -> System.out.println("  " + l));
    }

    static void check(boolean ok, String what) {
        if (!ok) throw new AssertionError(what);
    }
}
