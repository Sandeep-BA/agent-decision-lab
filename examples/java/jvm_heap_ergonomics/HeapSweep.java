// Author: Sandeep Belgavi. Original example: sweep -XX:MaxRAM and compare the JVM's default heap with the
// HotSpot rule in Arguments::set_heap_size (jdk23u). Run: java HeapSweep.java          (prints a table)
//                                                          java HeapSweep.java --check  (asserts the rule)
import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;

public class HeapSweep {
    static final long MIB = 1024L * 1024L;
    static final long DEFAULT_MAX_HEAP = 126L * MIB; // ScaleForWordSize(96M) on a 64-bit JVM

    /** The rule from Arguments::set_heap_size when -Xmx is not set. Percentages as in -XX flags. */
    static long expectedMaxHeap(long physMem, double maxPct, double minPct) {
        long reasonableMax = (long) (physMem * maxPct / 100.0);
        long reasonableMin = (long) (physMem * minPct / 100.0);
        if (reasonableMin < DEFAULT_MAX_HEAP) {
            return align(reasonableMin);           // small machine
        }
        return align(Math.max(reasonableMax, DEFAULT_MAX_HEAP));
    }

    /** HotSpot rounds the heap up to its heap alignment; 2 MiB matches every case measured here (G1, JDK 23). */
    static long align(long v) {
        return (v + 2 * MIB - 1) / (2 * MIB) * (2 * MIB);
    }

    static long measure(String maxRam, String... extra) throws Exception {
        String java = Path.of(System.getProperty("java.home"), "bin", "java").toString();
        List<String> cmd = new ArrayList<>(List.of(java, "-XX:MaxRAM=" + maxRam));
        cmd.addAll(List.of(extra));
        cmd.addAll(List.of("-XX:+PrintFlagsFinal", "-version"));
        Process p = new ProcessBuilder(cmd).redirectErrorStream(true).start();
        long heap = -1;
        try (BufferedReader r = new BufferedReader(new InputStreamReader(p.getInputStream(), StandardCharsets.UTF_8))) {
            for (String line; (line = r.readLine()) != null; ) {
                String[] f = line.trim().split("\\s+");
                if (f.length >= 4 && f[1].equals("MaxHeapSize")) {
                    heap = Long.parseLong(f[3]);
                }
            }
        }
        p.waitFor();
        return heap;
    }

    static long bytes(String s) {
        char u = Character.toLowerCase(s.charAt(s.length() - 1));
        long n = Long.parseLong(s.substring(0, s.length() - 1));
        return u == 'g' ? n * 1024 * MIB : n * MIB;
    }

    public static void main(String[] args) throws Exception {
        boolean check = args.length > 0 && args[0].equals("--check");
        String[] sizes = {"64m", "128m", "200m", "256m", "512m", "1g", "4g", "16g"};
        String[][] variants = {{}, {"-XX:MaxRAMPercentage=75"}, {"-XX:MinRAMPercentage=80"}};
        double[][] pcts = {{25, 50}, {75, 50}, {25, 80}};
        int failures = 0;
        System.out.println("java " + System.getProperty("java.version") + " on " + System.getProperty("os.name"));
        System.out.println("MaxRAM  default  MaxRAMPercentage=75  MinRAMPercentage=80   (MiB)");
        for (String size : sizes) {
            StringBuilder row = new StringBuilder(String.format("%-7s", size));
            for (int v = 0; v < variants.length; v++) {
                long got = measure(size, variants[v]);
                long want = expectedMaxHeap(bytes(size), pcts[v][0], pcts[v][1]);
                row.append(String.format("  %8d", got / MIB));
                if (got != want) {
                    failures++;
                    row.append(" (rule says ").append(want / MIB).append(")");
                }
            }
            System.out.println(row);
        }
        if (check) {
            if (failures > 0) {
                System.out.println("FAIL: " + failures + " cells differ from the rule");
                System.exit(1);
            }
            System.out.println("OK: every cell matches the HotSpot rule");
        }
    }
}
