package app;
import bookstore.Channel;
// Author: Sandeep Belgavi. Compiled once against enum version 1.
public class Route {
    static String expr(Channel c) { return switch (c) { case WEB -> "web desk"; case STORE -> "store desk"; }; }
    static String stmt(Channel c) { String s = "unrouted"; switch (c) { case WEB: s = "web desk"; break; case STORE: s = "store desk"; break; } return s; }
    public static void main(String[] a) {
        Channel p = Channel.valueOf("PHONE");
        System.out.println("old-style statement: " + stmt(p));
        try { System.out.println("expression: " + expr(p)); } catch (Throwable t) { System.out.println("expression threw: " + t); }
    }
}
