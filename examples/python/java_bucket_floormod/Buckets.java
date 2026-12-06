// Probe: sign of hashCode-based bucket indexes. Author: Sandeep Belgavi.
public class Buckets {
    public static void main(String[] args) {
        String[] keys = {"CASE-1001", "polygenelubricants", "GydZG_", "DESIGNING WORKHOUSES"};
        int n = 16;
        for (String k : keys) {
            int h = k.hashCode();
            System.out.printf("%s hash=%d abs=%d abs%%n=%d %%n=%d floorMod=%d mask=%d%n",
                k, h, Math.abs(h), Math.abs(h) % n, h % n, Math.floorMod(h, n), (h & 0x7fffffff) % n);
        }
        int bad = Integer.MIN_VALUE;
        System.out.println("abs(MIN_VALUE)=" + Math.abs(bad) + " absExact throws: " + throwsOn(bad));
        int shards = 10;
        System.out.println("n=10: abs(MIN)%10=" + (Math.abs(bad) % shards) + " floorMod=" + Math.floorMod(bad, shards) + " mask=" + ((bad & 0x7fffffff) % shards));
        System.out.println("java.version=" + System.getProperty("java.version"));
    }
    static String throwsOn(int v) {
        try { Math.absExact(v); return "no"; } catch (ArithmeticException e) { return "yes: " + e.getMessage(); }
    }
}
