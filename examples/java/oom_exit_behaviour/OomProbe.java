// Author: Sandeep Belgavi. What happens to a JVM when one thread hits OutOfMemoryError.
import java.nio.ByteBuffer;
import java.util.*;
import java.util.concurrent.*;

public class OomProbe {
    static final List<Object> hold = new ArrayList<>();
    static void fillHeap() { List<long[]> l = new ArrayList<>(); while (true) l.add(new long[256 * 1024]); }   // 2 MiB chunks
    static void fillDirect() { List<ByteBuffer> l = new ArrayList<>(); while (true) l.add(ByteBuffer.allocateDirect(4 << 20)); }

    public static void main(String[] args) throws Exception {
        String mode = args[0];
        if (mode.contains("handler")) Thread.setDefaultUncaughtExceptionHandler((t, e) -> {
            System.out.println("handler: uncaught in " + t.getName() + ": " + e);
            if (e instanceof VirtualMachineError) Runtime.getRuntime().halt(3);
        });
        Runnable work = mode.startsWith("direct") ? OomProbe::fillDirect : OomProbe::fillHeap;
        if (mode.endsWith("thread") || mode.endsWith("thread-handler")) {
            Thread t = new Thread(work, "worker"); t.start(); t.join();
            System.out.println("main: worker thread ended, alive=" + t.isAlive());
        } else if (mode.endsWith("executor")) {
            ExecutorService ex = Executors.newFixedThreadPool(1);
            Future<?> f = ex.submit(work);
            try { f.get(); } catch (ExecutionException e) { System.out.println("main: future failed with " + e.getCause()); }
            hold.clear();
            System.out.println("main: pool still accepts work: " + ex.submit(() -> "ok").get());
            ex.shutdown();
        } else if (mode.endsWith("caught")) {
            try { work.run(); } catch (OutOfMemoryError e) { hold.clear(); System.out.println("main: caught " + e.getMessage()); }
        }
        System.out.println("main: still running after OOM, exiting normally");
    }
}
