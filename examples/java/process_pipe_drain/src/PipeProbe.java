// Author: Sandeep Belgavi. Original teaching example; synthetic output only.
// Shows that a parent which waits for a child process before reading its output can block once the
// child fills the operating system pipe, and compares four ways of handling the child's output.
//
//   javac -d out src/PipeProbe.java && java -cp out PipeProbe   run every experiment, one line per result
//   java -cp out PipeProbe child N E   (internal) write N bytes to stdout and E bytes to stderr, then exit
//
// The child is this same class started in a new JVM, so the probe needs only a JDK.

import java.io.File;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.file.Files;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.TimeUnit;

public class PipeProbe {
    static final long WAIT_MS = 4000;

    public static void main(String[] args) throws Exception {
        if (args.length == 3 && args[0].equals("child")) {
            child(Integer.parseInt(args[1]), Integer.parseInt(args[2]));
            return;
        }
        System.out.println("java.version | " + System.getProperty("java.version"));
        System.out.println("os | " + System.getProperty("os.name").split(" ")[0]);
        threshold();
        for (int size : new int[] {1_000, 1_000_000}) {
            System.out.println(waitFirst(size, 0));
            System.out.println(stdoutThenStderr(size, size));
            System.out.println(drainBoth(size, size));
            System.out.println(merged(size, size));
            System.out.println(discard(size, size));
            System.out.println(toFile(size, size));
        }
    }

    // The child: write the requested bytes in 512-byte chunks and flush each one.
    static void child(int out, int err) throws IOException {
        byte[] chunk = new byte[512];
        java.util.Arrays.fill(chunk, (byte) 'x');
        write(System.out, chunk, out);
        write(System.err, chunk, err);
    }

    static void write(OutputStream s, byte[] chunk, int n) throws IOException {
        for (int left = n; left > 0; left -= chunk.length) {
            s.write(chunk, 0, Math.min(chunk.length, left));
            s.flush();
        }
    }

    static ProcessBuilder childBuilder(int out, int err) {
        String java = ProcessHandle.current().info().command().orElse("java");
        String cp = new File(PipeProbe.class.getProtectionDomain().getCodeSource().getLocation().getPath()).getPath();
        List<String> cmd = new ArrayList<>(List.of(java, "-cp", cp, "PipeProbe", "child", String.valueOf(out), String.valueOf(err)));
        return new ProcessBuilder(cmd);
    }

    // Anti-pattern: wait first, read later. Returns true if the child exited within WAIT_MS.
    static boolean exitsBeforeRead(int out) throws Exception {
        Process p = childBuilder(out, 0).redirectError(ProcessBuilder.Redirect.DISCARD).start();
        boolean exited = p.waitFor(WAIT_MS, TimeUnit.MILLISECONDS);
        if (!exited) {
            p.destroyForcibly().waitFor();
        } else {
            p.getInputStream().readAllBytes();
        }
        return exited;
    }

    // Binary search for the largest stdout size a child can write while nobody reads.
    static void threshold() throws Exception {
        int lo = 1024, hi = 1 << 20;
        if (!exitsBeforeRead(lo)) { System.out.println("threshold | below " + lo); return; }
        if (exitsBeforeRead(hi)) { System.out.println("threshold | above " + hi); return; }
        while (hi - lo > 512) {
            int mid = (lo + hi) / 2 / 512 * 512;
            if (exitsBeforeRead(mid)) lo = mid; else hi = mid;
        }
        System.out.println("threshold | wait-first exits at " + lo + " bytes and blocks at " + hi + " bytes (512-byte chunks)");
    }

    static String waitFirst(int out, int err) throws Exception {
        boolean exited = exitsBeforeRead(out);
        return "wait-first | stdout " + out + " | " + (exited ? "exited" : "still running after " + WAIT_MS + " ms, destroyed");
    }

    // Anti-pattern: read stdout to the end, then stderr. The child writes stdout first, then stderr.
    static String stdoutThenStderr(int out, int err) throws Exception {
        Process p = childBuilder(out, err).start();
        CompletableFuture<Integer> o = CompletableFuture.supplyAsync(() -> count(p.getInputStream()));
        try {
            int read = o.get(WAIT_MS, TimeUnit.MILLISECONDS);
            int e = count(p.getErrorStream());
            p.waitFor();
            return "stdout-then-stderr | stdout " + out + " stderr " + err + " | read " + read + " + " + e + " | exit " + p.exitValue();
        } catch (java.util.concurrent.TimeoutException ex) {
            p.destroyForcibly().waitFor();
            return "stdout-then-stderr | stdout " + out + " stderr " + err + " | stdout never reached end of stream within " + WAIT_MS + " ms, destroyed";
        }
    }

    static String drainBoth(int out, int err) throws Exception {
        Process p = childBuilder(out, err).start();
        CompletableFuture<Integer> e = CompletableFuture.supplyAsync(() -> count(p.getErrorStream()));
        int o = count(p.getInputStream());
        boolean exited = p.waitFor(WAIT_MS, TimeUnit.MILLISECONDS);
        return "drain-both | stdout " + out + " stderr " + err + " | read " + o + " + " + e.join() + " | " + (exited ? "exit " + p.exitValue() : "timeout");
    }

    static String merged(int out, int err) throws Exception {
        Process p = childBuilder(out, err).redirectErrorStream(true).start();
        int o = count(p.getInputStream());
        boolean exited = p.waitFor(WAIT_MS, TimeUnit.MILLISECONDS);
        return "merged | stdout " + out + " stderr " + err + " | read " + o + " | " + (exited ? "exit " + p.exitValue() : "timeout");
    }

    static String discard(int out, int err) throws Exception {
        Process p = childBuilder(out, err).redirectOutput(ProcessBuilder.Redirect.DISCARD).redirectError(ProcessBuilder.Redirect.DISCARD).start();
        boolean exited = p.waitFor(WAIT_MS, TimeUnit.MILLISECONDS);
        return "discard | stdout " + out + " stderr " + err + " | " + (exited ? "exit " + p.exitValue() : "timeout");
    }

    static String toFile(int out, int err) throws Exception {
        File f = Files.createTempFile("pipe-probe", ".log").toFile();
        try {
            Process p = childBuilder(out, err).redirectErrorStream(true).redirectOutput(f).start();
            boolean exited = p.waitFor(WAIT_MS, TimeUnit.MILLISECONDS);
            return "to-file | stdout " + out + " stderr " + err + " | file " + f.length() + " bytes | " + (exited ? "exit " + p.exitValue() : "timeout");
        } finally {
            f.delete();
        }
    }

    static int count(InputStream in) {
        try (in) {
            return in.readAllBytes().length;
        } catch (IOException ex) {
            throw new RuntimeException(ex);
        }
    }
}
