// Author: Sandeep Belgavi. Original teaching example: what one exception does to a periodic task,
// and three defences (catch inside the task, observe the future, watch a heartbeat).
import java.time.Duration;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.concurrent.atomic.AtomicLong;

public class PeriodicTaskProbe {
    static final long PERIOD_MS = 50, OBSERVE_MS = 600;

    /** A synthetic stock-sync job for Belgavi's Book Store that fails once, on its third run. */
    static Runnable flakySync(AtomicInteger runs) {
        return () -> {
            int n = runs.incrementAndGet();
            if (n == 3) throw new IllegalStateException("supplier feed returned no rows on run " + n);
        };
    }

    /** Defence 1: never let an exception escape a periodic task. Errors (OutOfMemoryError etc.) still escape. */
    static Runnable catching(String name, Runnable body, AtomicInteger failures) {
        return () -> {
            try {
                body.run();
            } catch (RuntimeException e) {
                failures.incrementAndGet();
                System.out.println("  [" + name + "] run failed and was logged: " + e.getMessage());
            }
        };
    }

    static void report(String label, AtomicInteger runs, ScheduledFuture<?> f) {
        System.out.println(label + ": runs=" + runs.get() + " isDone=" + f.isDone() + " isCancelled=" + f.isCancelled());
        if (f.isDone() && !f.isCancelled()) {
            try { f.get(); } catch (ExecutionException e) { System.out.println("  future.get() -> " + e.getCause()); }
            catch (InterruptedException e) { Thread.currentThread().interrupt(); }
        }
    }

    public static void main(String[] args) throws Exception {
        System.out.println("java.version=" + System.getProperty("java.version"));
        Thread.setDefaultUncaughtExceptionHandler((t, e) -> System.out.println("  default uncaught handler saw: " + e));

        for (boolean fixedRate : new boolean[] {true, false}) {
            ScheduledExecutorService ex = Executors.newScheduledThreadPool(1);
            AtomicInteger runs = new AtomicInteger();
            ScheduledFuture<?> f = fixedRate
                ? ex.scheduleAtFixedRate(flakySync(runs), 0, PERIOD_MS, TimeUnit.MILLISECONDS)
                : ex.scheduleWithFixedDelay(flakySync(runs), 0, PERIOD_MS, TimeUnit.MILLISECONDS);
            Thread.sleep(OBSERVE_MS);
            report((fixedRate ? "scheduleAtFixedRate" : "scheduleWithFixedDelay") + ", no catch", runs, f);
            ex.shutdownNow();
        }

        ScheduledExecutorService ex = Executors.newScheduledThreadPool(1);
        AtomicInteger runs = new AtomicInteger(), failures = new AtomicInteger();
        ScheduledFuture<?> f = ex.scheduleAtFixedRate(catching("stock-sync", flakySync(runs), failures), 0, PERIOD_MS, TimeUnit.MILLISECONDS);
        Thread.sleep(OBSERVE_MS);
        // The exact run count depends on timing, so print only whether it kept running past run 3.
        System.out.println("scheduleAtFixedRate, catching wrapper: kept running after run 3=" + (runs.get() > 3) + " isDone=" + f.isDone());
        System.out.println("  failures logged=" + failures.get() + " (still scheduled: " + !f.isDone() + ")");
        ex.shutdownNow();

        // Defence 3: a heartbeat a separate checker can read; stale means the job stopped, whatever the reason.
        ScheduledExecutorService jobs = Executors.newScheduledThreadPool(1), checker = Executors.newScheduledThreadPool(1);
        AtomicLong lastSuccess = new AtomicLong(System.nanoTime());
        AtomicInteger hbRuns = new AtomicInteger();
        Runnable sync = flakySync(hbRuns);
        jobs.scheduleAtFixedRate(() -> { sync.run(); lastSuccess.set(System.nanoTime()); }, 0, PERIOD_MS, TimeUnit.MILLISECONDS);
        CompletableFuture<Long> staleAfter = new CompletableFuture<>();
        long start = System.nanoTime();
        checker.scheduleAtFixedRate(() -> {
            long age = Duration.ofNanos(System.nanoTime() - lastSuccess.get()).toMillis();
            if (age > 3 * PERIOD_MS) staleAfter.complete(Duration.ofNanos(System.nanoTime() - start).toMillis());
        }, PERIOD_MS, PERIOD_MS / 2, TimeUnit.MILLISECONDS);
        long detected = staleAfter.get(5, TimeUnit.SECONDS);
        System.out.println("heartbeat checker: job stopped after runs=" + hbRuns.get()
            + "; stale heartbeat detected " + (detected > 0 ? "yes" : "no") + " (threshold 3 periods = " + 3 * PERIOD_MS + " ms)");
        jobs.shutdownNow();
        checker.shutdownNow();
    }
}
