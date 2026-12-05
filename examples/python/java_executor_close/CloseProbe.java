import java.util.concurrent.*;
import java.util.*;

/** ExecutorService.close() probe. Author: Sandeep Belgavi. Synthetic tasks only. */
public class CloseProbe {
    static long ms(long t0) { return (System.nanoTime() - t0) / 1_000_000; }

    public static void main(String[] args) throws Exception {
        // 1. close() waits for a slow task to finish.
        long t0 = System.nanoTime();
        try (ExecutorService ex = Executors.newFixedThreadPool(2)) {
            ex.submit(() -> { sleep(800); return "slow"; });
        }
        System.out.println("close_waits_for_slow_task_ms=" + ms(t0));

        // 2. close() runs queued tasks too: 4 x 300 ms on one thread.
        t0 = System.nanoTime();
        List<String> done = Collections.synchronizedList(new ArrayList<>());
        try (ExecutorService ex = Executors.newSingleThreadExecutor()) {
            for (int i = 0; i < 4; i++) { int n = i; ex.submit(() -> { sleep(300); done.add("t" + n); }); }
        }
        System.out.println("queued_tasks_completed=" + done.size() + " elapsed_ms=" + ms(t0));

        // 3. A task that ignores interrupts: interrupt the closing thread; close() calls shutdownNow() and keeps waiting.
        t0 = System.nanoTime();
        Thread main = Thread.currentThread();
        Thread interrupter = new Thread(() -> { sleep(300); main.interrupt(); });
        interrupter.start();
        ExecutorService ex3 = Executors.newFixedThreadPool(1);
        ex3.submit(() -> { long end = System.nanoTime() + 1_200_000_000L; while (System.nanoTime() < end) { /* busy, ignores interrupt */ } });
        ex3.close();
        System.out.println("uninterruptible_task_close_ms=" + ms(t0) + " interrupt_flag_restored=" + Thread.interrupted());

        // 4. An interruptible task: interrupting the closing thread cancels it via shutdownNow().
        t0 = System.nanoTime();
        Thread interrupter2 = new Thread(() -> { sleep(300); main.interrupt(); });
        interrupter2.start();
        ExecutorService ex4 = Executors.newFixedThreadPool(1);
        Future<?> f4 = ex4.submit(() -> { try { Thread.sleep(5_000); } catch (InterruptedException e) { return "interrupted"; } return "finished"; });
        ex4.close();
        System.out.println("interruptible_task_close_ms=" + ms(t0) + " result=" + f4.get() + " interrupt_flag_restored=" + Thread.interrupted());

        // 5. Bounded alternative: shutdown + awaitTermination with a deadline, then shutdownNow.
        t0 = System.nanoTime();
        ExecutorService ex5 = Executors.newFixedThreadPool(1);
        Future<?> f5 = ex5.submit(() -> { try { Thread.sleep(5_000); return "finished"; } catch (InterruptedException e) { return "interrupted"; } });
        ex5.shutdown();
        boolean clean = ex5.awaitTermination(500, TimeUnit.MILLISECONDS);
        if (!clean) ex5.shutdownNow();
        boolean after = ex5.awaitTermination(1, TimeUnit.SECONDS);
        System.out.println("bounded_shutdown_ms=" + ms(t0) + " clean=" + clean + " terminated_after_now=" + after + " result=" + f5.get());

        // 6. Virtual-thread-per-task executor also waits in close().
        t0 = System.nanoTime();
        try (ExecutorService vex = Executors.newVirtualThreadPerTaskExecutor()) {
            for (int i = 0; i < 1000; i++) vex.submit(() -> sleep(400));
        }
        System.out.println("virtual_1000_tasks_close_ms=" + ms(t0));
        System.out.println("java.version=" + System.getProperty("java.version"));
    }
    static void sleep(long m) { try { Thread.sleep(m); } catch (InterruptedException e) { Thread.currentThread().interrupt(); } }
}
