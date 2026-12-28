// Java side of the plus sign probe. Author: Sandeep Belgavi.
import java.net.URI;
import java.net.URLDecoder;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;

public class Encode {
    public static void main(String[] args) throws Exception {
        for (String v : new String[] {"C++ basics", "2026-12-28T10:00:00+05:30", "50% off"}) {
            System.out.println("URLEncoder.encode\t" + v + "\t" + URLEncoder.encode(v, StandardCharsets.UTF_8));
            System.out.println("new URI(parts)\t" + v + "\t" + new URI("http", "localhost", "/", "q=" + v, null).getRawQuery().substring(2));
        }
        for (String q : new String[] {"a+b", "a%20b", "a%2Bb"}) {
            System.out.println("URLDecoder.decode\t" + q + "\t" + URLDecoder.decode(q, StandardCharsets.UTF_8));
            System.out.println("URI.getQuery\t" + q + "\t" + URI.create("http://localhost/?" + q).getQuery());
        }
    }
}
