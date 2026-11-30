// Author: Sandeep Belgavi. What java.net.URL equals and hashCode do with host names, measured with a counting resolver.
import java.net.URI;
import java.net.URL;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Set;

public final class UrlProbe {
    static URL url(String s) throws Exception { return URI.create(s).toURL(); }

    static int lookupsDuring(ThrowingRunnable r) throws Exception {
        int before = CountingResolverProvider.LOOKUPS.get();
        r.run();
        return CountingResolverProvider.LOOKUPS.get() - before;
    }

    interface ThrowingRunnable { void run() throws Exception; }

    public static void main(String[] args) throws Exception {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("java.version", System.getProperty("java.version"));
        URL shop = url("https://shop.bookstore.example/orders/BK-1001");
        URL help = url("https://help.bookstore.example/orders/BK-1001");
        URL cdn = url("https://cdn.bookstore.example/orders/BK-1001");
        URL ghostA = url("https://old-promo.bookstore.example/orders/BK-1001");
        URL ghostB = url("https://OLD-PROMO.bookstore.example/orders/BK-1001");
        out.put("construct_lookups", lookupsDuring(() -> url("https://shop.bookstore.example/x")));
        final boolean[] eq = new boolean[4];
        out.put("equals_shop_help_lookups", lookupsDuring(() -> eq[0] = shop.equals(help)));
        out.put("equals_shop_help", eq[0]);
        out.put("equals_shop_cdn_lookups", lookupsDuring(() -> eq[1] = shop.equals(cdn)));
        out.put("equals_shop_cdn", eq[1]);
        URI shopUri = shop.toURI(), helpUri = help.toURI();
        out.put("uri_equals_shop_help_lookups", lookupsDuring(() -> eq[2] = shopUri.equals(helpUri)));
        out.put("uri_equals_shop_help", eq[2]);
        out.put("equals_unresolvable_case_variants_lookups", lookupsDuring(() -> eq[3] = ghostA.equals(ghostB)));
        out.put("equals_unresolvable_case_variants", eq[3]);
        out.put("uri_equals_unresolvable_case_variants", ghostA.toURI().equals(ghostB.toURI()));
        final int[] hc = new int[2];
        out.put("hashcode_shop_and_help_lookups", lookupsDuring(() -> { hc[0] = shop.hashCode(); hc[1] = help.hashCode(); }));
        out.put("hashcode_shop_equals_help", hc[0] == hc[1]);
        Set<URL> urls = new HashSet<>();
        out.put("hashset_add_50_urls_on_50_hosts_lookups", lookupsDuring(() -> {
            for (int i = 0; i < 50; i++) {
                String host = "branch" + (i + 1) + ".bookstore.example";
                urls.add(url("https://" + host + "/orders/BK-" + (2000 + i)));
            }
        }));
        out.put("hashset_size_after_50_adds", urls.size());
        Set<URL> pair = new HashSet<>();
        pair.add(shop);
        pair.add(help);
        out.put("hashset_of_shop_and_help_size", pair.size());
        out.put("hashset_contains_again_lookups", lookupsDuring(() -> urls.contains(url("https://branch7.bookstore.example/orders/BK-2006"))));
        Set<URI> uris = new HashSet<>();
        out.put("uri_hashset_add_50_urls_on_50_new_hosts_lookups", lookupsDuring(() -> {
            for (int i = 0; i < 50; i++) uris.add(URI.create("https://branch" + (100 + i) + ".bookstore.example/orders/BK-" + (3000 + i)));
        }));
        out.put("total_lookups", CountingResolverProvider.LOOKUPS.get());
        StringBuilder sb = new StringBuilder();
        out.forEach((k, v) -> sb.append(k).append('=').append(v).append('\n'));
        System.out.print(sb);
    }
}
