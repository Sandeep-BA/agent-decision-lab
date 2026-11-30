import java.io.IOException;
import java.nio.file.*;
import java.util.stream.Stream;

/** Counts this process's OS handles while Files.lines/list streams are left open. Author: Sandeep Belgavi. Windows only (uses PowerShell). */
public class HandleCountProbe {
    static long handles() throws Exception {
        long pid = ProcessHandle.current().pid();
        Process p = new ProcessBuilder("powershell", "-NoProfile", "-Command", "(Get-Process -Id " + pid + ").HandleCount").redirectErrorStream(true).start();
        String out = new String(p.getInputStream().readAllBytes()).trim();
        p.waitFor();
        return Long.parseLong(out);
    }

    public static void main(String[] args) throws Exception {
        int n = Integer.parseInt(args.length > 0 ? args[0] : "2000");
        Path dir = Files.createTempDirectory("hc");
        Path f = dir.resolve("orders.csv");
        Files.writeString(f, "CASE-3101,refund,640\nCASE-3102,return,0\n");
        System.out.println("java " + System.getProperty("java.version") + " on " + System.getProperty("os.name") + ", n=" + n);
        System.gc(); Thread.sleep(300);
        long base = handles();
        for (int i = 0; i < n; i++) { try (Stream<String> s = Files.lines(f)) { s.count(); } }
        long closed = handles();
        for (int i = 0; i < n; i++) { Files.lines(f).count(); }
        long leaked = handles();
        Stream<Path>[] keep = new Stream[n];
        for (int i = 0; i < n; i++) { keep[i] = Files.list(dir); keep[i].count(); }
        long listed = handles();
        System.gc(); Thread.sleep(500); System.gc(); Thread.sleep(500);
        long afterGcLinesOnly = handles();
        for (Stream<Path> s : keep) s.close();
        long afterCloseList = handles();
        System.out.printf("baseline=%d%nafter %d closed Files.lines=%d (delta %+d)%nafter %d unclosed Files.lines=%d (delta %+d)%nafter %d unclosed Files.list still referenced=%d (delta %+d)%nafter System.gc()=%d (delta %+d)%nafter closing the Files.list streams=%d (delta %+d)%n",
            base, n, closed, closed - base, n, leaked, leaked - closed, n, listed, listed - leaked, afterGcLinesOnly, afterGcLinesOnly - listed, afterCloseList, afterCloseList - afterGcLinesOnly);
        boolean ok = closed - base < 50                       // closed streams leave nothing behind
            && leaked - closed > 50                            // unclosed, unreachable streams pile up until a GC
            && listed - leaked >= n - 50                       // unclosed streams that are still referenced: one handle each
            && afterCloseList - afterGcLinesOnly <= -(n - 50); // close() releases them
        System.out.println(ok ? "CHECK pass: handles follow close(), not the end of the stream" : "CHECK fail");
        if (!ok) System.exit(1);
    }
}
