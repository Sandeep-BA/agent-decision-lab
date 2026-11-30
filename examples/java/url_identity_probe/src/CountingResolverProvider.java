// Author: Sandeep Belgavi. A resolver provider (JDK 18+, JEP 418) that answers from a fixed table and counts lookups.
import java.net.InetAddress;
import java.net.UnknownHostException;
import java.net.spi.InetAddressResolver;
import java.net.spi.InetAddressResolverProvider;
import java.util.Map;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.stream.Stream;

public final class CountingResolverProvider extends InetAddressResolverProvider {
    public static final AtomicInteger LOOKUPS = new AtomicInteger();
    // Synthetic table: two shop hosts share one address (TEST-NET-1, RFC 5737); branchN hosts map to TEST-NET-2.
    private static final Map<String, byte[]> TABLE = Map.of(
            "shop.bookstore.example", new byte[] {(byte) 192, 0, 2, 10},
            "help.bookstore.example", new byte[] {(byte) 192, 0, 2, 10},
            "cdn.bookstore.example", new byte[] {(byte) 192, 0, 2, 20});

    @Override
    public InetAddressResolver get(Configuration configuration) {
        return new InetAddressResolver() {
            @Override
            public Stream<InetAddress> lookupByName(String host, LookupPolicy policy) throws UnknownHostException {
                LOOKUPS.incrementAndGet();
                String h = host.toLowerCase();
                byte[] a = TABLE.get(h);
                if (a == null && h.matches("branch[0-9]+[.]bookstore[.]example")) {
                    int n = Integer.parseInt(h.substring(6, h.indexOf('.')));
                    a = new byte[] {(byte) 198, 51, 100, (byte) n};
                }
                if (a == null) throw new UnknownHostException(host);
                return Stream.of(InetAddress.getByAddress(host, a));
            }

            @Override
            public String lookupByAddress(byte[] addr) throws UnknownHostException {
                throw new UnknownHostException("reverse lookups are not used here");
            }
        };
    }

    @Override
    public String name() {
        return "counting-table-resolver";
    }
}
