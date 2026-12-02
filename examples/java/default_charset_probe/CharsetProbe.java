// Author: Sandeep Belgavi.
// JEP 400 probe: what the default charset changes when a JDK 18+ program reads a legacy
// windows-1252 file. Compile with `javac -encoding UTF-8 -d out CharsetProbe.java`, then run
// `java -cp out CharsetProbe --check`. The checker starts itself three times with different flags.
// Output is ASCII only (code points are printed as U+XXXX), so the console encoding cannot
// change what the checker reads.
import java.io.BufferedReader;
import java.io.FileReader;
import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.Charset;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.HexFormat;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

public class CharsetProbe {
    // windows-1252 bytes of "Café £5" plus a newline (8 bytes): E9 is e-acute, A3 is the pound sign.
    static final String FIXTURE_HEX = "436166e920a3350a";
    static final Path FIXTURE = Path.of("orders-cp1252.bin");
    static final List<List<String>> RUNS = List.of(List.of(), List.of("-Dfile.encoding=COMPAT"), List.of("-Dfile.encoding=UTF-8"));

    static String codepoints(String s) {
        return s.codePoints().mapToObj(c -> String.format("U+%04X", c)).toList().toString();
    }

    static void probe(Path f) throws IOException {
        System.out.println("java.version=" + System.getProperty("java.version"));
        System.out.println("defaultCharset=" + Charset.defaultCharset());
        for (String k : List.of("file.encoding", "native.encoding", "sun.jnu.encoding", "stdout.encoding", "stderr.encoding")) {
            System.out.println(k + "=" + System.getProperty(k));
        }
        try (BufferedReader r = new BufferedReader(new FileReader(f.toFile()))) {   // implicit default charset
            System.out.println("FileReader(default)=" + codepoints(r.readLine()));
        }
        try (BufferedReader r = Files.newBufferedReader(f, Charset.forName("windows-1252"))) {
            System.out.println("explicit windows-1252=" + codepoints(r.readLine()));
        }
        try {
            Files.readAllLines(f);                                                     // always UTF-8, reports errors
            System.out.println("Files.readAllLines=ok");
        } catch (IOException e) {
            System.out.println("Files.readAllLines=" + e.getClass().getSimpleName());
        }
        System.out.println("getBytes().length=" + "Café".getBytes().length);    // implicit default charset
    }

    static Map<String, String> runChild(List<String> flags) throws Exception {
        String java = ProcessHandle.current().info().command().orElse("java");
        List<String> cmd = new ArrayList<>(List.of(java));
        cmd.addAll(flags);
        cmd.addAll(List.of("-cp", System.getProperty("java.class.path"), "CharsetProbe", "--probe", FIXTURE.toString()));
        Process p = new ProcessBuilder(cmd).redirectErrorStream(true).start();
        String out;
        try (InputStream in = p.getInputStream()) {
            out = new String(in.readAllBytes(), StandardCharsets.US_ASCII);
        }
        if (p.waitFor() != 0) throw new IllegalStateException("probe failed: " + out);
        Map<String, String> m = new LinkedHashMap<>();
        for (String line : out.split("\\R")) {
            int i = line.indexOf('=');
            if (i > 0) m.put(line.substring(0, i), line.substring(i + 1));
        }
        return m;
    }

    static int failures = 0;

    static void expect(boolean ok, String what) {
        System.out.println((ok ? "PASS " : "FAIL ") + what);
        if (!ok) failures++;
    }

    public static void main(String[] args) throws Exception {
        if (args.length == 2 && args[0].equals("--probe")) {
            probe(Path.of(args[1]));
            return;
        }
        if (args.length != 1 || !args[0].equals("--check")) {
            System.err.println("usage: java -cp out CharsetProbe --check");
            System.exit(2);
        }
        byte[] want = HexFormat.of().parseHex(FIXTURE_HEX);
        if (!Files.exists(FIXTURE)) Files.write(FIXTURE, want);
        expect(java.util.Arrays.equals(Files.readAllBytes(FIXTURE), want), "fixture holds the eight windows-1252 bytes " + FIXTURE_HEX);

        StringBuilder record = new StringBuilder();
        List<Map<String, String>> results = new ArrayList<>();
        for (List<String> flags : RUNS) {
            Map<String, String> m = runChild(flags);
            results.add(m);
            record.append("### java ").append(String.join(" ", flags)).append('\n');
            m.forEach((k, v) -> record.append(k).append('=').append(v).append('\n'));
        }
        Map<String, String> def = results.get(0), compat = results.get(1), utf8 = results.get(2);
        String nativeEnc = def.get("native.encoding");
        String legacy = "[U+0043, U+0061, U+0066, U+00E9, U+0020, U+00A3, U+0035]";
        String replaced = "[U+0043, U+0061, U+0066, U+FFFD, U+0020, U+FFFD, U+0035]";
        int feature = Runtime.version().feature();
        expect(feature >= 18, "JDK 18 or later (JEP 400 applies); running " + feature);
        expect("UTF-8".equals(def.get("defaultCharset")), "default run: default charset is UTF-8");
        expect(replaced.equals(def.get("FileReader(default)")), "default run: FileReader silently replaces E9 and A3 with U+FFFD");
        expect("5".equals(def.get("getBytes().length")), "default run: getBytes() of the e-acute word is 5 bytes");
        expect(def.equals(utf8), "-Dfile.encoding=UTF-8 gives exactly the default results");
        expect(Charset.forName(compat.get("defaultCharset")).equals(Charset.forName(nativeEnc)), "COMPAT: default charset equals native.encoding (" + nativeEnc + ")");
        for (Map<String, String> m : results) {
            expect(legacy.equals(m.get("explicit windows-1252")), "explicit windows-1252 reader decodes the legacy bytes in every run");
            expect("MalformedInputException".equals(m.get("Files.readAllLines")), "Files.readAllLines (always UTF-8) throws in every run");
        }
        if ("Cp1252".equals(nativeEnc)) {
            expect(legacy.equals(compat.get("FileReader(default)")) && "4".equals(compat.get("getBytes().length")),
                    "COMPAT on a windows-1252 host: FileReader decodes correctly and getBytes() is 4 bytes");
        }
        Path recorded = Path.of("expected-jdk23-windows-cp1252.txt");
        if (feature == 23 && "Cp1252".equals(nativeEnc) && Files.exists(recorded)) {
            String now = record.toString().replaceAll("java.version=[^\n]*", "java.version=23");
            String then = Files.readString(recorded, StandardCharsets.US_ASCII).replace("\r\n", "\n").replaceAll("java.version=[^\n]*", "java.version=23");
            expect(now.equals(then), "full output matches the recorded JDK 23 / windows-1252 run");
        } else {
            System.out.println("INFO recorded-output comparison skipped: this host is JDK " + feature + " with native.encoding " + nativeEnc);
        }
        if (args.length == 1 && System.getenv("WRITE_RECORD") != null) Files.writeString(recorded, record, StandardCharsets.US_ASCII);
        System.out.print(record);
        System.out.println(failures == 0 ? "ALL CHECKS PASSED" : failures + " CHECK(S) FAILED");
        System.exit(failures == 0 ? 0 : 1);
    }
}
