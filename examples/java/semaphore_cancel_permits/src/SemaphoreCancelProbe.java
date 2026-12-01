// Author: Sandeep Belgavi. Original teaching probe: cancelling tasks that use a java.util.concurrent.Semaphore.
// Four ways to pair acquire and release, each run with the same cancellations. Prints permits and peak concurrency.
// Deterministic: latches decide which tasks are waiting or running when they are cancelled. No dependencies.

import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.Semaphore;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.atomic.AtomicInteger;

public class SemaphoreCancelProbe {
    static final int LIMIT = 2;          // at most two calls to the slow catalogue service
    static final int WAITERS = 5;        // tasks cancelled while still waiting in acquire()
    static final int RUNNERS = 2;        // tasks cancelled while holding a permit

    /** One permit a task may hold; release() returns it at most once, whoever calls it. */
    static final class Permit {
        private final Semaphore sem;
        private final AtomicBoolean held = new AtomicBoolean();
        Permit(Semaphore sem) { this.sem = sem; }
        void acquire() throws InterruptedException { sem.acquire(); held.set(true); }
        void release() { if (held.compareAndSet(true, false)) sem.release(); }
    }

    interface Body { void run(Semaphore sem, Permit permit, CountDownLatch running, CountDownLatch release) throws InterruptedException; }

    // 1. release in a finally that also covers acquire(): an interrupted acquire still releases
    static final Body FINALLY_COVERS_ACQUIRE = (sem, p, running, release) -> {
        try { sem.acquire(); running.countDown(); release.await(); }
        finally { sem.release(); }
    };
    // 2. acquire before try: release only what was acquired
    static final Body ACQUIRE_BEFORE_TRY = (sem, p, running, release) -> {
        sem.acquire();
        try { running.countDown(); release.await(); }
        finally { sem.release(); }
    };
    // 3. acquire before try, but the cancelling code also "gives the permit back" (see run()): two releases
    static final Body CANCELLER_ALSO_RELEASES = ACQUIRE_BEFORE_TRY;
    // 4. a Permit object owned by the task and the canceller; whoever releases first wins
    static final Body GUARDED_PERMIT = (sem, p, running, release) -> {
        p.acquire();
        try { running.countDown(); release.await(); }
        finally { p.release(); }
    };

    static void run(String name, Body body, boolean cancellerReleases) throws Exception {
        Semaphore sem = new Semaphore(LIMIT);
        ExecutorService pool = Executors.newCachedThreadPool();
        CountDownLatch holdersRunning = new CountDownLatch(LIMIT);
        CountDownLatch release = new CountDownLatch(1);
        List<Future<?>> holders = new ArrayList<>();
        List<Permit> holderPermits = new ArrayList<>();
        for (int i = 0; i < LIMIT; i++) {
            Permit permit = new Permit(sem);
            holderPermits.add(permit);
            holders.add(pool.submit(() -> { body.run(sem, permit, holdersRunning, release); return null; }));
        }
        holdersRunning.await();
        List<Future<?>> waiters = new ArrayList<>();
        List<Permit> waiterPermits = new ArrayList<>();
        for (int i = 0; i < WAITERS; i++) {
            Permit permit = new Permit(sem);
            waiterPermits.add(permit);
            waiters.add(pool.submit(() -> { body.run(sem, permit, new CountDownLatch(1), release); return null; }));
        }
        while (sem.getQueueLength() < WAITERS) Thread.sleep(5);
        // cancel the waiting tasks and the RUNNERS tasks that hold permits
        for (int i = 0; i < WAITERS; i++) {
            waiters.get(i).cancel(true);
            if (cancellerReleases) {
                if (body == GUARDED_PERMIT) waiterPermits.get(i).release(); else sem.release();
            }
        }
        for (int i = 0; i < RUNNERS; i++) {
            holders.get(i).cancel(true);
            if (cancellerReleases) {
                if (body == GUARDED_PERMIT) holderPermits.get(i).release(); else sem.release();
            }
        }
        pool.shutdown();
        pool.awaitTermination(5, TimeUnit.SECONDS);
        int after = sem.availablePermits();
        // now run 12 tasks through the same semaphore and record peak concurrency
        AtomicInteger inside = new AtomicInteger(), peak = new AtomicInteger();
        ExecutorService pool2 = Executors.newFixedThreadPool(12);
        CountDownLatch go = new CountDownLatch(1);
        for (int i = 0; i < 12; i++) {
            pool2.submit(() -> {
                go.await();
                sem.acquire();
                try {
                    int now = inside.incrementAndGet();
                    peak.accumulateAndGet(now, Math::max);
                    Thread.sleep(40);
                    inside.decrementAndGet();
                } finally { sem.release(); }
                return null;
            });
        }
        go.countDown();
        pool2.shutdown();
        pool2.awaitTermination(10, TimeUnit.SECONDS);
        System.out.printf("%-26s limit %d, permits after cancellations %d, peak concurrent calls afterwards %d%n",
                name, LIMIT, after, peak.get());
    }

    public static void main(String[] args) throws Exception {
        System.out.println("java " + System.getProperty("java.version") + "; " + WAITERS + " waiting and " + RUNNERS + " running tasks cancelled with cancel(true)");
        run("finally covers acquire", FINALLY_COVERS_ACQUIRE, false);
        run("acquire before try", ACQUIRE_BEFORE_TRY, false);
        run("canceller also releases", CANCELLER_ALSO_RELEASES, true);
        run("guarded permit", GUARDED_PERMIT, true);
    }
}
