package shop.help;

import shop.ReturnRules;

// Compiled once against version 1 of the rules. Author: Sandeep Belgavi.
public final class Desk {
    public static void main(String[] args) {
        System.out.println("constant   " + ReturnRules.WINDOW_DAYS);
        System.out.println("text       " + ReturnRules.NOTICE);
        System.out.println("boxed      " + ReturnRules.BOXED_DAYS);
        System.out.println("from call  " + ReturnRules.FROM_METHOD);
        System.out.println("method     " + ReturnRules.windowDays());
        System.out.println("20 days    " + label(20));
    }

    static String label(int days) {
        switch (days) {
            case ReturnRules.WINDOW_DAYS: return "last day";
            default: return days < ReturnRules.WINDOW_DAYS ? "accept" : "refuse";
        }
    }
}
