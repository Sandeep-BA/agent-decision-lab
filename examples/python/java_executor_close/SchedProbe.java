import java.util.concurrent.*;
/** Scheduled executor close probe. Author: Sandeep Belgavi. */
public class SchedProbe {
    public static void main(String[] a) throws Exception {
        long t0 = System.nanoTime();
        try (ScheduledExecutorService s = Executors.newScheduledThreadPool(1)) {
            s.schedule(() -> System.out.println("delayed task ran"), 1500, TimeUnit.MILLISECONDS);
        }
        System.out.println("delayed_close_ms=" + (System.nanoTime() - t0) / 1_000_000);
        t0 = System.nanoTime();
        ScheduledThreadPoolExecutor p = new ScheduledThreadPoolExecutor(1);
        p.setExecuteExistingDelayedTasksAfterShutdownPolicy(false);
        p.schedule(() -> System.out.println("should not run"), 1500, TimeUnit.MILLISECONDS);
        p.close();
        System.out.println("policy_false_close_ms=" + (System.nanoTime() - t0) / 1_000_000);
        t0 = System.nanoTime();
        try (ScheduledExecutorService s = Executors.newScheduledThreadPool(1)) {
            s.scheduleAtFixedRate(() -> {}, 0, 100, TimeUnit.MILLISECONDS);
        }
        System.out.println("periodic_close_ms=" + (System.nanoTime() - t0) / 1_000_000);
    }
}
