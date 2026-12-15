import java.time.Duration;
import java.time.Instant;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.atomic.AtomicInteger;
import jdk.jfr.consumer.RecordedEvent;
import jdk.jfr.consumer.RecordingStream;

/**
 * Stream JFR lock-contention and GC events in-process and measure how late each one arrives. Author: Sandeep Belgavi.
 *
 * <p>Three contention episodes on one lock: holds of 5 ms, 5 ms and 120 ms while a second thread waits.
 * With the default 20 ms threshold only the long one is recorded. Pass another threshold in ms as the first
 * argument. Also enables a misspelled event name to show that JFR accepts it silently.
 */
public class JfrLockStream {
    static final Object CASE_LOCK = new Object();

    public static void main(String[] args) throws Exception {
        long thresholdMs = args.length > 0 ? Long.parseLong(args[0]) : 20;
        AtomicInteger contended = new AtomicInteger(), gcs = new AtomicInteger(), below = new AtomicInteger(), typo = new AtomicInteger();
        CountDownLatch seen = new CountDownLatch(1);
        try (RecordingStream rs = new RecordingStream()) {
            rs.enable("jdk.JavaMonitorEnter").withThreshold(Duration.ofMillis(thresholdMs)).withStackTrace();
            rs.enable("jdk.GarbageCollection");
            rs.enable("jdk.JavaMonitorEnterr"); // misspelled on purpose: accepted without an error
            rs.onEvent("jdk.JavaMonitorEnterr", e -> typo.incrementAndGet());
            rs.onEvent("jdk.JavaMonitorEnter", e -> {
                contended.incrementAndGet();
                long lateMs = Duration.between(e.getEndTime(), Instant.now()).toMillis();
                System.out.printf("monitor-enter thread=%s waited=%d ms delivered %d ms after it ended, monitorClass=%s, previousOwner=%s, top frame=%s%n",
                        e.getThread().getJavaName(), e.getDuration().toMillis(), lateMs,
                        e.getClass("monitorClass") == null ? "none" : e.getClass("monitorClass").getName(),
                        e.getThread("previousOwner") == null ? "none" : e.getThread("previousOwner").getJavaName(),
                        e.getStackTrace() == null ? "none" : e.getStackTrace().getFrames().get(0).getMethod().getName());
                seen.countDown();
            });
            rs.onEvent("jdk.GarbageCollection", e -> {
                gcs.incrementAndGet();
                System.out.printf("gc name=%s cause=%s pause-sum=%d us delivered %d ms after it ended%n",
                        e.getString("name"), e.getString("cause"), e.getDuration("sumOfPauses").toNanos() / 1000,
                        Duration.between(e.getEndTime(), Instant.now()).toMillis());
            });
            rs.startAsync();
            Thread.sleep(500);
            // Two short holds (below the threshold) and one long hold (above it).
            for (long holdMs : new long[] {5, 5, 120}) {
                Thread holder = new Thread(() -> { synchronized (CASE_LOCK) { sleep(holdMs); } }, "case-holder");
                holder.start();
                Thread.sleep(2);
                Thread waiter = new Thread(() -> { synchronized (CASE_LOCK) { } }, "case-waiter-" + holdMs);
                waiter.start();
                holder.join();
                waiter.join();
                if (holdMs < thresholdMs) below.incrementAndGet();
            }
            System.gc();
            boolean any = seen.await(5, java.util.concurrent.TimeUnit.SECONDS);
            Thread.sleep(2500);
            System.out.printf("threshold=%d ms short holds=%d contended events=%d gc events=%d misspelled-name events=%d first event within 5 s=%s%n",
                    thresholdMs, below.get(), contended.get(), gcs.get(), typo.get(), any);
        }
    }

    static void sleep(long ms) {
        try { Thread.sleep(ms); } catch (InterruptedException e) { Thread.currentThread().interrupt(); }
    }
}
