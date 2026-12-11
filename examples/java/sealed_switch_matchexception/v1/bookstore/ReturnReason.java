package bookstore;
// Author: Sandeep Belgavi. Version 1 of the hierarchy.
public sealed interface ReturnReason permits ReturnReason.Damaged, ReturnReason.WrongItem {
    record Damaged(String note) implements ReturnReason {}
    record WrongItem(String isbn) implements ReturnReason {}
}
