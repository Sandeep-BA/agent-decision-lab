// ByteBuffer position/limit probe. Author: Sandeep Belgavi. Synthetic data only.
import java.io.ByteArrayOutputStream;
import java.nio.ByteBuffer;
import java.nio.channels.Channels;
import java.nio.channels.WritableByteChannel;
import java.nio.charset.StandardCharsets;

public class ByteBufferProbe {
    static String s(ByteBuffer b) {
        return "pos=" + b.position() + " lim=" + b.limit() + " cap=" + b.capacity() + " rem=" + b.remaining();
    }

    /** A channel that accepts at most `max` bytes per write, like a socket with a full send buffer. */
    static final class TrickleChannel implements WritableByteChannel {
        final ByteArrayOutputStream sink = new ByteArrayOutputStream();
        final int max;
        TrickleChannel(int max) { this.max = max; }
        public int write(ByteBuffer src) {
            int n = Math.min(max, src.remaining());
            for (int i = 0; i < n; i++) sink.write(src.get());
            return n;
        }
        public boolean isOpen() { return true; }
        public void close() {}
    }

    public static void main(String[] args) throws Exception {
        byte[] msg = "CASE-1501 refund approved".getBytes(StandardCharsets.US_ASCII); // 25 bytes
        System.out.println("java " + System.getProperty("java.version"));

        ByteBuffer b = ByteBuffer.allocate(32);
        System.out.println("allocate(32):        " + s(b));
        b.put(msg);
        System.out.println("put 25 bytes:        " + s(b));
        // Bug 1: write without flip -> sends the 7 unused bytes after the data
        TrickleChannel c1 = new TrickleChannel(64);
        c1.write(b.duplicate());
        System.out.println("write without flip sends " + c1.sink.size() + " bytes: " + java.util.Arrays.toString(c1.sink.toByteArray()));
        b.flip();
        System.out.println("flip:                " + s(b));
        // Partial writes: loop until no bytes remain
        TrickleChannel c2 = new TrickleChannel(10);
        int calls = 0;
        while (b.hasRemaining()) { c2.write(b); calls++; System.out.println("  after write " + calls + ": " + s(b)); }
        System.out.println("loop sent " + c2.sink.size() + " bytes in " + calls + " calls: " + c2.sink.toString(StandardCharsets.US_ASCII));

        // Bug 2: a single write call with a partial channel loses the tail silently if the caller then clears
        ByteBuffer b2 = ByteBuffer.wrap(msg);
        TrickleChannel c3 = new TrickleChannel(10);
        c3.write(b2);
        System.out.println("single write then clear: sent " + c3.sink.size() + ", unsent " + b2.remaining() + " discarded by clear()");
        b2.clear();

        // Bug 3: flip twice -> limit becomes the current position (0) and the buffer looks empty
        ByteBuffer b3 = ByteBuffer.allocate(32);
        b3.put(msg);
        b3.flip();
        b3.flip();
        System.out.println("flip twice:          " + s(b3));

        // compact vs clear when a reader consumed only part of the data
        ByteBuffer r = ByteBuffer.allocate(16);
        r.put("CASE-15".getBytes(StandardCharsets.US_ASCII));   // first network read: 7 bytes
        r.flip();
        byte[] head = new byte[5]; r.get(head);                  // parser consumes "CASE-"
        System.out.println("after partial parse: " + s(r) + " consumed=" + new String(head, StandardCharsets.US_ASCII));
        ByteBuffer rc = r.duplicate();
        r.compact();
        System.out.println("compact:             " + s(r) + " (kept '15', ready to append)");
        r.put("02 ok".getBytes(StandardCharsets.US_ASCII));
        r.flip();
        byte[] rest = new byte[r.remaining()]; r.get(rest);
        System.out.println("after next read+flip reads: " + new String(rest, StandardCharsets.US_ASCII));
        rc.clear();
        System.out.println("clear instead:       " + s(rc) + " (the unread '15' will be overwritten)");

        // rewind vs flip for re-reading
        ByteBuffer w = ByteBuffer.wrap(msg);
        w.get(new byte[25]);
        w.rewind();
        System.out.println("rewind after full read: " + s(w));

        // BufferOverflowException when putting past limit
        ByteBuffer small = ByteBuffer.allocate(8);
        try { small.put(msg); } catch (java.nio.BufferOverflowException e) { System.out.println("put 25 into 8: BufferOverflowException, " + s(small)); }
        // BufferUnderflowException when reading an int after flip with 3 bytes
        ByteBuffer three = ByteBuffer.allocate(8); three.put(new byte[]{1, 2, 3}); three.flip();
        try { three.getInt(); } catch (java.nio.BufferUnderflowException e) { System.out.println("getInt with 3 remaining: BufferUnderflowException, " + s(three)); }
        // slice shares content but has independent position/limit
        ByteBuffer base = ByteBuffer.wrap(msg); base.position(10);
        ByteBuffer sl = base.slice();
        sl.put(0, (byte) 'R');
        System.out.println("slice: " + s(sl) + " base[10] now " + (char) base.get(10));
    }
}
