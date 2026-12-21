/*
 * Author: Sandeep Belgavi. Original teaching example for aicassindra.com.
 *
 * Shows that the default serialVersionUID of a Serializable class is computed from its shape, so an
 * edit that does not touch the stored fields (a new method, a changed modifier) changes it, and an
 * object written by the old build can no longer be read by the new one.
 *
 * The program compiles several versions of one class, ReturnRequest, into separate class loaders
 * with the in-process compiler (javax.tools), serializes an instance with version A and reads the
 * bytes with each version. Synthetic help-desk data only. JDK 17+ with the compiler module.
 *
 * Run:  java UidDrift.java          (prints the table)
 *       java UidDrift.java --check  (asserts the expected outcomes)
 */
import java.io.*;
import java.net.URI;
import java.util.*;
import javax.tools.*;

public class UidDrift {

    static final String BASE = """
        public class ReturnRequest implements java.io.Serializable {
            %s
            private String caseId = "CASE-7301";
            private String isbn = "978-0-00-000000-1";
            private int quantity = 1;
            %s
        }
        """;

    /** name, extra declarations before the fields, extra declarations after the fields. */
    static final String[][] VERSIONS = {
        {"A  original", "", ""},
        {"B  adds a method", "", "public boolean isBulk() { return quantity > 5; }"},
        {"C  adds a field", "", "private String reason = \"damaged\";"},
        {"D  pins the UID, then adds a method", "private static final long serialVersionUID = 1L;", "public boolean isBulk() { return quantity > 5; }"},
        {"E  pins the UID, original shape", "private static final long serialVersionUID = 1L;", ""},
        {"F  pins the old computed UID, adds a method", "private static final long serialVersionUID = %dL;", "public boolean isBulk() { return quantity > 5; }"},
        {"G  only reorders the methods", "", "public String toString() { return caseId; } public int hashCode() { return 7; }"},
        {"H  same as G, other order", "", "public int hashCode() { return 7; } public String toString() { return caseId; }"},
        {"I  pins the old computed UID, adds a field", "private static final long serialVersionUID = %dL;", "private String reason = \"damaged\"; public String reason() { return reason; }"},
    };

    /** Compile one source into its own class loader and return the class. */
    static Class<?> compile(String source) throws Exception {
        JavaCompiler compiler = ToolProvider.getSystemJavaCompiler();
        Map<String, ByteArrayOutputStream> out = new HashMap<>();
        JavaFileManager fm = new ForwardingJavaFileManager<>(compiler.getStandardFileManager(null, null, null)) {
            @Override public JavaFileObject getJavaFileForOutput(Location l, String name, JavaFileObject.Kind k, FileObject s) {
                return new SimpleJavaFileObject(URI.create("mem:///" + name + ".class"), k) {
                    @Override public OutputStream openOutputStream() { return out.computeIfAbsent(name, n -> new ByteArrayOutputStream()); }
                };
            }
        };
        JavaFileObject src = new SimpleJavaFileObject(URI.create("string:///ReturnRequest.java"), JavaFileObject.Kind.SOURCE) {
            @Override public CharSequence getCharContent(boolean ignore) { return source; }
        };
        if (!compiler.getTask(null, fm, null, List.of("-g:none"), null, List.of(src)).call()) throw new IllegalStateException("compile failed");
        ClassLoader loader = new ClassLoader(null) {
            @Override protected Class<?> findClass(String name) throws ClassNotFoundException {
                ByteArrayOutputStream b = out.get(name);
                if (b == null) throw new ClassNotFoundException(name);
                byte[] bytes = b.toByteArray();
                return defineClass(name, bytes, 0, bytes.length);
            }
        };
        return loader.loadClass("ReturnRequest");
    }

    static String source(String[] v, long oldUid) {
        String before = v[1].contains("%d") ? String.format(v[1], oldUid) : v[1];
        return String.format(BASE, before, v[2]);
    }

    static long uid(Class<?> c) {
        return ObjectStreamClass.lookup(c).getSerialVersionUID();
    }

    static byte[] write(Object o) throws IOException {
        ByteArrayOutputStream b = new ByteArrayOutputStream();
        try (ObjectOutputStream s = new ObjectOutputStream(b)) { s.writeObject(o); }
        return b.toByteArray();
    }

    static String read(byte[] bytes, ClassLoader loader) {
        try (ObjectInputStream in = new ObjectInputStream(new ByteArrayInputStream(bytes)) {
            @Override protected Class<?> resolveClass(ObjectStreamClass d) throws ClassNotFoundException {
                return Class.forName(d.getName(), false, loader);
            }
        }) {
            Object o = in.readObject();
            String extra = "";
            try { extra = ", reason=" + o.getClass().getMethod("reason").invoke(o); } catch (ReflectiveOperationException ignored) { }
            return "read " + o.getClass().getSimpleName() + extra;
        } catch (InvalidClassException e) {
            return "InvalidClassException";
        } catch (Exception e) {
            return e.getClass().getSimpleName();
        }
    }

    public static List<String[]> run() throws Exception {
        Class<?> a = compile(source(VERSIONS[0], 0));
        long aUid = uid(a);
        byte[] fromA = write(a.getDeclaredConstructor().newInstance());
        Class<?> e = compile(source(VERSIONS[4], 0));
        byte[] fromE = write(e.getDeclaredConstructor().newInstance());
        List<String[]> rows = new ArrayList<>();
        for (String[] v : VERSIONS) {
            Class<?> c = compile(source(v, aUid));
            rows.add(new String[] {v[0], Long.toString(uid(c)), read(fromA, c.getClassLoader()), read(fromE, c.getClassLoader())});
        }
        return rows;
    }

    public static void main(String[] args) throws Exception {
        List<String[]> rows = run();
        if (args.length > 0 && args[0].equals("--check")) { check(rows); return; }
        System.out.println("java " + System.getProperty("java.version"));
        System.out.printf("%-44s %22s  %-24s %s%n", "version of ReturnRequest", "serialVersionUID", "bytes written by A", "bytes written by E");
        for (String[] r : rows) System.out.printf("%-44s %22s  %-24s %s%n", r[0], r[1], r[2], r[3]);
    }

    static void check(List<String[]> rows) {
        Map<String, String[]> m = new LinkedHashMap<>();
        for (String[] r : rows) m.put(r[0].substring(0, 1), r);
        int n = 0;
        n += expect(m.get("A")[2].equals("read ReturnRequest"), "A reads its own bytes");
        n += expect(!m.get("B")[1].equals(m.get("A")[1]), "a new method changes the computed UID");
        n += expect(m.get("B")[2].equals("InvalidClassException"), "B cannot read A");
        n += expect(m.get("C")[2].equals("InvalidClassException"), "C cannot read A");
        n += expect(m.get("D")[1].equals("1") && m.get("D")[3].equals("read ReturnRequest"), "a pinned UID survives a new method");
        n += expect(m.get("D")[2].equals("InvalidClassException"), "pinning later does not read old bytes");
        n += expect(m.get("F")[1].equals(m.get("A")[1]) && m.get("F")[2].equals("read ReturnRequest"), "pinning the old computed UID reads old bytes");
        n += expect(m.get("G")[1].equals(m.get("H")[1]), "method order does not change the UID");
        n += expect(m.get("I")[2].equals("read ReturnRequest, reason=null"), "an added field reads as its default, not its initializer");
        System.out.println(n + " checks passed on java " + System.getProperty("java.version"));
    }

    static int expect(boolean ok, String what) {
        if (!ok) { System.out.println("FAIL: " + what); System.exit(1); }
        return 1;
    }
}
