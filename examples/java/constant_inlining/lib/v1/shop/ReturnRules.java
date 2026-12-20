package shop;

// Version 1 of the shared rules JAR. Author: Sandeep Belgavi.
public final class ReturnRules {
    public static final int WINDOW_DAYS = 30;                 // constant variable: copied into callers
    public static final String NOTICE = "Return within 30 days";   // also copied
    public static final Integer BOXED_DAYS = 30;              // not a constant variable: read from this class
    public static final int FROM_METHOD = windowDays();       // not a constant expression: read from this class

    public static int windowDays() { return 30; }
}
