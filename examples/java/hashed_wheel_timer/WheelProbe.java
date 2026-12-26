import io.netty.util.HashedWheelTimer;
import java.util.*;
import java.util.concurrent.*;

/** Author: Sandeep Belgavi. Lateness, blocking and cancellation of Netty HashedWheelTimer beside ScheduledThreadPoolExecutor. */
public class WheelProbe {
    static final int[] DELAYS = {210, 250, 290, 310, 350, 1010, 1690};

    static Map<Integer, Long> wheel(long tickMs, int slots, int blockMs) throws Exception {
        var timer = new HashedWheelTimer(Thread.ofPlatform().daemon().factory(), tickMs, TimeUnit.MILLISECONDS, slots);
        var out = new ConcurrentSkipListMap<Integer, Long>();
        var done = new CountDownLatch(DELAYS.length);
        timer.start();
        for (int d : DELAYS) {
            long due = System.nanoTime() + d * 1_000_000L;
            timer.newTimeout(t -> {
                out.put(d, (System.nanoTime() - due) / 1_000_000);
                if (d == 210 && blockMs > 0) Thread.sleep(blockMs);
                done.countDown();
            }, d, TimeUnit.MILLISECONDS);
        }
        done.await(10, TimeUnit.SECONDS);
        timer.stop();
        return out;
    }

    static Map<Integer, Long> pool() throws Exception {
        var ex = Executors.newSingleThreadScheduledExecutor();
        var out = new ConcurrentSkipListMap<Integer, Long>();
        var done = new CountDownLatch(DELAYS.length);
        for (int d : DELAYS) {
            long due = System.nanoTime() + d * 1_000_000L;
            ex.schedule(() -> { out.put(d, (System.nanoTime() - due) / 1_000_000); done.countDown(); }, d, TimeUnit.MILLISECONDS);
        }
        done.await(10, TimeUnit.SECONDS);
        ex.shutdown();
        return out;
    }

    public static void main(String[] a) throws Exception {
        System.out.println("java " + Runtime.version() + ", lateness in ms by delay");
        for (int i = 1; i <= 3; i++) System.out.println("wheel tick=100 slots=8 run " + i + " " + wheel(100, 8, 0));
        System.out.println("wheel tick=20 slots=8 " + wheel(20, 8, 0));
        System.out.println("wheel tick=100 slots=8, the 210 ms callback sleeps 400 ms " + wheel(100, 8, 400));
        System.out.println("scheduled pool, one thread " + pool());

        int n = 100_000;
        for (boolean remove : new boolean[]{false, true}) {
            var ex = new ScheduledThreadPoolExecutor(1);
            ex.setRemoveOnCancelPolicy(remove);
            var fs = new ArrayList<ScheduledFuture<?>>(n);
            for (int i = 0; i < n; i++) fs.add(ex.schedule(() -> { }, 30, TimeUnit.SECONDS));
            for (var f : fs) f.cancel(false);
            System.out.println("scheduled pool, removeOnCancel=" + remove + ": still queued after cancelling " + n + ": " + ex.getQueue().size());
            ex.shutdownNow();
        }
        var timer = new HashedWheelTimer(Thread.ofPlatform().daemon().factory(), 100, TimeUnit.MILLISECONDS, 512);
        var ts = new ArrayList<io.netty.util.Timeout>(n);
        for (int i = 0; i < n; i++) ts.add(timer.newTimeout(t -> { }, 30, TimeUnit.SECONDS));
        for (var t : ts) t.cancel();
        long right = timer.pendingTimeouts();
        Thread.sleep(350);
        System.out.println("wheel: pending right after cancelling " + n + ": " + right + ", after 350 ms: " + timer.pendingTimeouts());
        timer.stop();
    }
}
