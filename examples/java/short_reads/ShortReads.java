import java.io.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.Arrays;
import java.util.zip.*;

/** How many bytes one read call returns from different streams. Author: Sandeep Belgavi. Run: java ShortReads.java */
public class ShortReads {
    static final int SIZE = 10_000;

    interface Client { String run(InputStream in) throws Exception; }

    /** Sends the 10,000 bytes in pieces of 4,000 with a pause between them, then closes. */
    static String overSocket(byte[] data, Client client) throws Exception {
        try (ServerSocket server = new ServerSocket(0, 5, InetAddress.getLoopbackAddress())) {
            Thread t = new Thread(() -> {
                try (Socket s = server.accept(); OutputStream out = s.getOutputStream()) {
                    s.setTcpNoDelay(true);
                    for (int at = 0; at < data.length; at += 4_000) {
                        out.write(data, at, Math.min(4_000, data.length - at));
                        out.flush();
                        Thread.sleep(150);
                    }
                } catch (IOException | InterruptedException e) { /* the client closed early */ }
            });
            t.start();
            try (Socket s = new Socket(server.getInetAddress(), server.getLocalPort()); InputStream in = s.getInputStream()) {
                Thread.sleep(50);
                String r = client.run(in);
                return r;
            } finally { t.join(); }
        }
    }

    static byte[] sample() {
        byte[] b = new byte[SIZE];
        for (int i = 0; i < SIZE; i++) b[i] = (byte) (1 + i % 100);
        return b;
    }

    static int zeros(byte[] b) { int n = 0; for (byte x : b) if (x == 0) n++; return n; }

    static String oneRead(InputStream in) throws IOException {
        byte[] buf = new byte[SIZE];
        int n = in.read(buf);
        return "returned " + n + ", zero bytes left in the array " + zeros(buf);
    }

    static String fullRead(InputStream in) throws IOException {
        byte[] buf = new byte[SIZE];
        int n = in.readNBytes(buf, 0, SIZE);
        return "returned " + n + ", zero bytes left in the array " + zeros(buf);
    }

    /** Two messages, each with a four byte length in front. */
    static byte[] frames() throws IOException {
        ByteArrayOutputStream b = new ByteArrayOutputStream();
        DataOutputStream d = new DataOutputStream(b);
        byte[] first = "A".repeat(6_000).getBytes(StandardCharsets.US_ASCII), second = "CASE-2001 closed".getBytes(StandardCharsets.US_ASCII);
        d.writeInt(first.length); d.write(first); d.writeInt(second.length); d.write(second);
        return b.toByteArray();
    }

    static String wrongFrames(InputStream raw) throws IOException {
        DataInputStream in = new DataInputStream(raw);
        byte[] first = new byte[in.readInt()];
        int n = in.read(first);
        int next = in.readInt();
        return "first message " + n + " of " + first.length + " bytes; length of the second message read as " + next;
    }

    static String rightFrames(InputStream raw) throws IOException {
        DataInputStream in = new DataInputStream(raw);
        byte[] first = new byte[in.readInt()];
        in.readFully(first);
        byte[] second = new byte[in.readInt()];
        in.readFully(second);
        return "first message " + first.length + " bytes; second message \"" + new String(second, StandardCharsets.US_ASCII) + "\"";
    }

    static void print(String name, String result) { System.out.printf("%-46s %s%n", name, result); }

    public static void main(String[] args) throws Exception {
        byte[] data = sample();
        System.out.println("java " + System.getProperty("java.version"));
        print("byte array, one read", oneRead(new ByteArrayInputStream(data)));
        Path f = Files.createTempFile("short", ".bin");
        try {
            Files.write(f, data);
            try (InputStream in = new FileInputStream(f.toFile())) { print("file, one read", oneRead(in)); }
            try (InputStream in = Files.newInputStream(f)) { print("Files.newInputStream, one read", oneRead(in)); }
        } finally { Files.delete(f); }
        ByteArrayOutputStream z = new ByteArrayOutputStream();
        try (GZIPOutputStream g = new GZIPOutputStream(z)) { g.write(data); }
        print("gzip in memory, one read", oneRead(new GZIPInputStream(new ByteArrayInputStream(z.toByteArray()))));
        java.util.Random r = new java.util.Random(7);
        byte[] noise = new byte[SIZE];
        for (int i = 0; i < SIZE; i++) noise[i] = (byte) (1 + r.nextInt(255));
        ByteArrayOutputStream z2 = new ByteArrayOutputStream();
        try (GZIPOutputStream g = new GZIPOutputStream(z2)) { g.write(noise); }
        print("gzip of random bytes, one read", oneRead(new GZIPInputStream(new ByteArrayInputStream(z2.toByteArray()))));
        InputStream two = new SequenceInputStream(new ByteArrayInputStream(data, 0, 3_000), new ByteArrayInputStream(data, 3_000, 7_000));
        print("two streams in sequence, one read", oneRead(two));
        print("socket, one read", overSocket(data, ShortReads::oneRead));
        print("socket in a BufferedInputStream, one read", overSocket(data, in -> oneRead(new BufferedInputStream(in, 16_384))));
        print("socket, available() at the start", overSocket(data, in -> "returned " + in.available()));
        print("socket, readNBytes(buf, 0, 10000)", overSocket(data, ShortReads::fullRead));
        print("socket, readNBytes(10000)", overSocket(data, in -> "returned an array of " + in.readNBytes(SIZE).length));
        print("socket, readNBytes(12000), stream ends", overSocket(data, in -> "returned an array of " + in.readNBytes(12_000).length));
        print("socket, readFully of 12000, stream ends", overSocket(data, in -> {
            try { new DataInputStream(in).readFully(new byte[12_000]); return "returned"; } catch (EOFException e) { return "EOFException"; } }));
        print("socket, skip(10000)", overSocket(data, in -> "returned " + in.skip(SIZE)));
        print("two streams in sequence, skip(10000)", "returned " + new SequenceInputStream(new ByteArrayInputStream(data, 0, 3_000), new ByteArrayInputStream(data, 3_000, 7_000)).skip(SIZE));
        print("frames, read(first)", overSocket(frames(), ShortReads::wrongFrames));
        print("frames, readFully", overSocket(frames(), ShortReads::rightFrames));
        print("after the end, read", String.valueOf(new ByteArrayInputStream(new byte[0]).read(new byte[4])));
        print("array of length 0, read", String.valueOf(new ByteArrayInputStream(data).read(new byte[0])));
    }
}
