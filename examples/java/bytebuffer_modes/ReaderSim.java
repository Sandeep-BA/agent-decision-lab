// ReaderSim.java - runs the lab's reader and writer on a real java.nio.ByteBuffer.
// Author: Sandeep Belgavi. Companion to "Java ByteBuffer Position, Limit and flip: The Read-Write Mode Bugs".
// Usage: java ReaderSim.java <capacity> <chunk> <compact|clear|none> <yes|no> <writeMax> <loop|single>
// Prints one line: records=<ok>/<corrupted> stalled=<true|false> delivered=<n> zeros=<n>
import java.nio.BufferOverflowException;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.util.List;

public class ReaderSim {
    static final byte[] STREAM = "CASE-1502 ok;CASE-1503 ok;CASE-1504 ok;".getBytes(StandardCharsets.US_ASCII);
    static final List<String> RECORDS = List.of("CASE-1502 ok", "CASE-1503 ok", "CASE-1504 ok");
    static final byte[] MESSAGE = "CASE-1501 refund approved".getBytes(StandardCharsets.US_ASCII);

    public static void main(String[] a) {
        int cap = Integer.parseInt(a[0]), chunk = Integer.parseInt(a[1]), writeMax = Integer.parseInt(a[4]);
        String prep = a[2];
        boolean flip = a[3].equals("yes"), loop = a[5].equals("loop");
        ByteBuffer b = ByteBuffer.allocate(cap);
        int sent = 0, reads = 0, ok = 0, bad = 0;
        boolean stalled = false;
        while (sent < STREAM.length && reads < 60) {
            if (!b.hasRemaining()) { stalled = true; break; }
            int n = Math.min(chunk, Math.min(STREAM.length - sent, b.remaining()));
            b.put(STREAM, sent, n);   // stands in for channel.read(b)
            sent += n;
            reads++;
            if (flip) b.flip();
            while (true) {
                int k = -1;
                for (int i = b.position(); i < b.limit(); i++) if (b.get(i) == ';') { k = i; break; }
                if (k < 0) break;
                byte[] rec = new byte[k - b.position()];
                b.get(rec);
                b.get(); // the ';'
                if (RECORDS.contains(new String(rec, StandardCharsets.US_ASCII))) ok++; else bad++;
            }
            if (prep.equals("compact")) b.compact();
            else if (prep.equals("clear")) b.clear();
        }
        ByteBuffer w = ByteBuffer.allocate(32);
        int delivered = 0, zeros = 0;
        try {
            w.put(MESSAGE);
            if (flip) w.flip();
            while (w.hasRemaining()) {
                int n = Math.min(writeMax, w.remaining());   // a channel that accepts at most writeMax bytes
                for (int i = 0; i < n; i++) { if (w.get() == 0) zeros++; else delivered++; }
                if (!loop) break;
            }
        } catch (BufferOverflowException e) {
            System.out.println("overflow");
        }
        System.out.println("records=" + ok + "/" + bad + " stalled=" + stalled + " delivered=" + delivered + " zeros=" + zeros);
    }
}
