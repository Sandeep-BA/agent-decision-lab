import java.nio.charset.StandardCharsets;
import java.util.zip.CRC32;

/**
 * Which of 8 partitions an order for the HISTORY shelf lands on, keyed three ways. Author: Sandeep Belgavi.
 * args[0]: identity hashes to compute first (stands in for any unrelated code that runs earlier);
 * args[1]: "thread" to compute the key on a new thread.
 */
public class ShelfPartition {
    enum Shelf { FICTION, HISTORY, SCIENCE }

    static final int PARTITIONS = 8;

    static int byEnumHashCode(Shelf s) { return Math.floorMod(s.hashCode(), PARTITIONS); }

    static int byName(Shelf s) { return Math.floorMod(s.name().hashCode(), PARTITIONS); }

    static int byCrc32(String key) {
        CRC32 crc = new CRC32();
        crc.update(key.getBytes(StandardCharsets.UTF_8));
        return (int) (crc.getValue() % PARTITIONS);
    }

    public static void main(String[] args) throws Exception {
        int warm = args.length > 0 ? Integer.parseInt(args[0]) : 0;
        boolean thread = args.length > 1 && args[1].equals("thread");
        for (int i = 0; i < warm; i++) new Object().hashCode();
        String[] out = new String[1];
        Runnable r = () -> out[0] = "enumHash=" + Shelf.HISTORY.hashCode()
            + " partitionByEnumHash=" + byEnumHashCode(Shelf.HISTORY)
            + " partitionByName=" + byName(Shelf.HISTORY)
            + " partitionByCrc32=" + byCrc32(Shelf.HISTORY.name() + "|978-0-00-000001-1");
        if (thread) { Thread t = new Thread(r); t.start(); t.join(); } else r.run();
        System.out.println(out[0]);
    }
}
