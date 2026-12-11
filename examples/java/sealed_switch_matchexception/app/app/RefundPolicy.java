package app;
import bookstore.ReturnReason;
// Author: Sandeep Belgavi. Compiled once against version 1.
public class RefundPolicy {
    static String exhaustive(ReturnReason r) {
        return switch (r) {
            case ReturnReason.Damaged d -> "full refund";
            case ReturnReason.WrongItem w -> "replace " + w.isbn();
        };
    }
    static String withDefault(ReturnReason r) {
        return switch (r) {
            case ReturnReason.Damaged d -> "full refund";
            case ReturnReason.WrongItem w -> "replace " + w.isbn();
            default -> "send to review queue";
        };
    }
    public static void main(String[] args) throws Exception {
        Class<?> late = Class.forName("bookstore.ReturnReason$LateDelivery");
        ReturnReason r = (ReturnReason) late.getDeclaredConstructors()[0].newInstance(3);
        System.out.println("withDefault: " + withDefault(r));
        try { System.out.println("exhaustive: " + exhaustive(r)); }
        catch (Throwable t) { System.out.println("exhaustive threw: " + t); }
    }
}
