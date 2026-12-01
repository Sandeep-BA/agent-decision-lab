// Author: Sandeep Belgavi. Original teaching probe for draining a ConcurrentHashMap of pending writes.
// It follows the shape of the 16 November 2026 google/adk-java fix (commit fca65ef, NodeRunner.moveEntries):
// "copy everything, then clear" against "copy each entry, then remove(key, copiedValue)".
// A hook in a ConcurrentHashMap subclass makes another writer act exactly once, between the copy and the cleanup,
// the same technique as the upstream regression test. Deterministic; no dependencies; synthetic keys.

import java.util.Map;
import java.util.TreeMap;
import java.util.concurrent.ConcurrentHashMap;
import java.util.function.Consumer;

public class ConcurrentMapDrainProbe {

    /** Pending deltas with a hook that runs once: at clear(), or at remove(k, v) for the trigger key,
     *  that is, after that key was copied and before it is cleaned up. */
    static final class Pending extends ConcurrentHashMap<String, Object> {
        private Consumer<Pending> hook;
        private final String trigger;
        Pending(Consumer<Pending> hook, String trigger) { this.hook = hook; this.trigger = trigger; }
        private void fire() { Consumer<Pending> h = hook; hook = null; if (h != null) h.accept(this); }
        @Override public boolean remove(Object key, Object value) { if (key.equals(trigger)) fire(); return super.remove(key, value); }
        @Override public void clear() { fire(); super.clear(); }
    }

    /** Before the fix: copy all, then clear. */
    static void copyThenClear(Map<String, Object> from, Map<String, Object> to) {
        to.putAll(from);
        from.clear();
    }

    /** After the fix: copy each entry, remove it only if it still holds the copied value. */
    static void moveEntries(Map<String, Object> from, Map<String, Object> to) {
        for (Map.Entry<String, Object> e : from.entrySet()) {
            to.put(e.getKey(), e.getValue());
            from.remove(e.getKey(), e.getValue());
        }
    }

    interface Drain { void apply(Map<String, Object> from, Map<String, Object> to); }

    /** Drain twice into two events, then fold them into the stored session state, as the runner would. */
    static String scenario(String name, Drain drain, Consumer<Pending> concurrentWrite, String trigger) {
        Pending pending = new Pending(concurrentWrite, trigger);
        pending.put("refund_status", "drafted");
        pending.put("attempt", 1);
        Map<String, Object> event1 = new TreeMap<>(), event2 = new TreeMap<>(), session = new TreeMap<>();
        drain.apply(pending, event1);
        drain.apply(pending, event2);   // the next event picks up whatever is still pending
        session.putAll(event1);
        session.putAll(event2);
        return String.format("%-44s event1 %s | event2 %s | stored %s | still pending %s",
                name, event1, event2, session, new TreeMap<>(pending));
    }

    public static void main(String[] args) {
        System.out.println("java " + System.getProperty("java.version"));
        Consumer<Pending> replace = m -> m.replace("attempt", 1, 2);                 // a newer value for a copied key
        Consumer<Pending> newKey = m -> m.put("approver", "Geetha");                 // a key that was not there at the copy
        Consumer<Pending> equal = m -> m.put("attempt", 1);                          // a write equal to the copied value
        Drain old = ConcurrentMapDrainProbe::copyThenClear, fix = ConcurrentMapDrainProbe::moveEntries;
        System.out.println(scenario("copy then clear, newer value written", old, replace, "attempt"));
        System.out.println(scenario("move entries, newer value after its copy", fix, replace, "attempt"));
        System.out.println(scenario("move entries, newer value before its copy", fix, replace, "refund_status"));
        System.out.println(scenario("copy then clear, new key written", old, newKey, "attempt"));
        System.out.println(scenario("move entries, new key written", fix, newKey, "attempt"));
        System.out.println(scenario("move entries, equal value after its copy", fix, equal, "attempt"));
        System.out.println(scenario("move entries, no concurrent write", fix, m -> { }, "attempt"));
    }
}
