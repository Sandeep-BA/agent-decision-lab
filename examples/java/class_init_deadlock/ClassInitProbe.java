// Author: Sandeep Belgavi
// Companion probe for "Class Initialization Deadlocks in Java: Two Threads, Two Classes and
// No Lock in the Dump" on aicassindra.com.
// Reproduces the interface/implementation initialization cycle described in
// Micronaut core pull request 14693, with synthetic help-desk names, and shows
// what the JVM reports while two threads wait on each other's class initialization.
//
// Usage: java ClassInitProbe.java cycle|holder|single
import java.lang.management.ManagementFactory;
import java.lang.management.ThreadInfo;
import java.lang.management.ThreadMXBean;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;

public class ClassInitProbe {

    // A gate that lets the probe hold one thread inside an initializer until the
    // other thread has started, so the interleaving is the same on every run.
    static final class Gate {
        static final CountDownLatch insideInterfaceInit = new CountDownLatch(1);
        static final CountDownLatch otherThreadStarted = new CountDownLatch(1);

        static <T> T pauseInsideInterfaceInit(java.util.function.Supplier<T> s) {
            insideInterfaceInit.countDown();
            try {
                otherThreadStarted.await(2, TimeUnit.SECONDS);
                Thread.sleep(200); // give the other thread time to reach its own initializer
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
            }
            return s.get();
        }
    }

    // ---- Shape 1: the cycle. The interface constant is an instance of an implementation.
    interface CaseFields {
        CaseFields EMPTY = Gate.pauseInsideInterfaceInit(CaseFieldsMap::new);
        int size();
        default boolean isEmpty() { return size() == 0; } // default method => implementations initialize this interface first
    }
    static class CaseFieldsMap implements CaseFields {
        public int size() { return 0; }
    }

    // ---- Shape 2: the fix used in the pull request. EMPTY is an anonymous class of the
    // interface itself, and the implementation's empty instance lives in a lazy holder.
    interface CaseFieldsFixed {
        CaseFieldsFixed EMPTY = Gate.pauseInsideInterfaceInit(() -> new CaseFieldsFixed() {
            public int size() { return 0; }
        });
        int size();
        default boolean isEmpty() { return size() == 0; }
    }
    static class CaseFieldsFixedMap implements CaseFieldsFixed {
        private static final class Holder { static final CaseFieldsFixedMap EMPTY_MAP = new CaseFieldsFixedMap(); }
        static CaseFieldsFixedMap empty() { return Holder.EMPTY_MAP; }
        public int size() { return 0; }
    }

    // ---- Shape 3: one thread, same cycle. The JVM lets the initializing thread proceed
    // and it reads a constant that is still null.
    interface Defaults {
        Defaults FIRST = new DefaultsImpl();
        Defaults SECOND = new DefaultsImpl();
        default String name() { return "defaults"; }
    }
    static class DefaultsImpl implements Defaults {
        static final String SEEN_SECOND = String.valueOf(Defaults.SECOND);
    }

    public static void main(String[] args) throws Exception {
        String mode = args.length > 0 ? args[0] : "cycle";
        System.out.println("java.version=" + System.getProperty("java.version") + " mode=" + mode);
        if (mode.equals("single")) {
            Object first = Defaults.FIRST;
            System.out.println("Defaults.FIRST initialized: " + (first != null));
            System.out.println("DefaultsImpl saw Defaults.SECOND as: " + DefaultsImpl.SEEN_SECOND);
            return;
        }
        boolean fixed = mode.equals("holder");
        Thread main2 = new Thread(() -> {
            Object v = fixed ? CaseFieldsFixed.EMPTY : CaseFields.EMPTY;
            System.out.println("case-intake read EMPTY: " + (v != null));
        }, "case-intake");
        Thread worker = new Thread(() -> {
            try { Gate.insideInterfaceInit.await(); } catch (InterruptedException e) { return; }
            Gate.otherThreadStarted.countDown();
            Object m = fixed ? CaseFieldsFixedMap.empty() : new CaseFieldsMap();
            System.out.println("case-router built a map: " + (m != null));
        }, "case-router");
        worker.setDaemon(true);
        main2.setDaemon(true);
        long t0 = System.nanoTime();
        worker.start();
        main2.start();
        main2.join(3000);
        worker.join(500);
        long ms = (System.nanoTime() - t0) / 1_000_000;
        boolean hung = main2.isAlive() || worker.isAlive();
        System.out.println("both threads finished: " + !hung + " (waited " + (ms >= 3000 ? ">=3000" : "<3000") + " ms)");
        ThreadMXBean mx = ManagementFactory.getThreadMXBean();
        long[] dl = mx.findDeadlockedThreads();
        System.out.println("ThreadMXBean.findDeadlockedThreads: " + (dl == null ? "null (none reported)" : dl.length + " threads"));
        for (Thread t : new Thread[] {main2, worker}) {
            ThreadInfo ti = mx.getThreadInfo(t.threadId(), 8);
            if (ti == null) continue;
            String top = "";
            for (StackTraceElement e : ti.getStackTrace()) {
                if (e.getClassName().startsWith("ClassInitProbe")) { top = e.getClassName().replace("ClassInitProbe$", "") + "." + e.getMethodName(); break; }
            }
            System.out.println(t.getName() + ": state=" + ti.getThreadState() + " lock=" + ti.getLockName() + " at " + top);
        }
        if (hung && args.length > 1 && args[1].equals("dump")) {
            // What a thread dump says about the two waiting threads.
            Process p = new ProcessBuilder("jcmd", String.valueOf(ProcessHandle.current().pid()), "Thread.print")
                .redirectErrorStream(true).start();
            String dump = new String(p.getInputStream().readAllBytes());
            p.waitFor();
            for (String name : new String[] {"case-intake", "case-router"}) {
                int i = dump.indexOf("\"" + name + "\"");
                if (i < 0) continue;
                String[] lines = dump.substring(i).split("\\R");
                for (int k = 0; k < Math.min(4, lines.length); k++) System.out.println("  dump| " + lines[k].strip().replaceAll("0x[0-9a-f]+", "0x.."));
            }
        }
        System.exit(0);
    }
}
