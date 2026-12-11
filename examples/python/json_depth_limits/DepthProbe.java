// Author: Sandeep Belgavi. Jackson streaming parser nesting-depth probe.
import com.fasterxml.jackson.core.*;
public class DepthProbe {
    static String run(JsonFactory f, int d) {
        String s = "[".repeat(d) + "]".repeat(d);
        try (JsonParser p = f.createParser(s)) { while (p.nextToken() != null) {} return "ok"; }
        catch (Exception e) { return e.getClass().getSimpleName() + ": " + e.getMessage().split("\n")[0]; }
    }
    public static void main(String[] a) {
        JsonFactory def = new JsonFactory();
        System.out.println("version " + com.fasterxml.jackson.core.json.PackageVersion.VERSION + " default maxNestingDepth " + def.streamReadConstraints().getMaxNestingDepth());
        for (int d : new int[]{999, 1000, 1001, 5000}) System.out.println("default " + d + " " + run(def, d));
        JsonFactory tight = JsonFactory.builder().streamReadConstraints(StreamReadConstraints.builder().maxNestingDepth(64).build()).build();
        for (int d : new int[]{64, 65}) System.out.println("max64 " + d + " " + run(tight, d));
    }
}
