package bookstore;
// Author: Sandeep Belgavi. Version 2 adds a permitted subtype.
public sealed interface ReturnReason permits ReturnReason.Damaged, ReturnReason.WrongItem, ReturnReason.LateDelivery {
    record Damaged(String note) implements ReturnReason {}
    record WrongItem(String isbn) implements ReturnReason {}
    record LateDelivery(int daysLate) implements ReturnReason {}
}
