import java.util.Properties;

/**
 * A start-up guard that accepts only an explicit verifying sslmode in a PostgreSQL JDBC URL. Author: Sandeep Belgavi.
 *
 * <p>Parses the URL with the driver's own Driver.parseURL, so decoding matches the driver, then refuses
 * anything but sslmode=verify-full or verify-ca. Needs no server. Run with a URL argument, or with no
 * argument to check a built-in list of examples.
 */
public class TlsStartupCheck {
    static void check(String url) {
        Properties p = org.postgresql.Driver.parseURL(url, new Properties());
        if (p == null) {
            throw new IllegalStateException("not a PostgreSQL JDBC URL");
        }
        String mode = p.getProperty("sslmode");
        if (!"verify-full".equals(mode) && !"verify-ca".equals(mode)) {
            throw new IllegalStateException("database connection must set sslmode=verify-full or verify-ca, got " + mode);
        }
    }

    public static void main(String[] args) {
        String[] urls = args.length > 0 ? args : new String[] {
            "jdbc:postgresql://db.internal/bookstore?sslmode=verify-full&sslrootcert=/etc/pg/root.crt",
            "jdbc:postgresql://db.internal/bookstore?sslmode=verify-ca",
            "jdbc:postgresql://db.internal/bookstore?ssl=on",
            "jdbc:postgresql://db.internal/bookstore?ssl=true",
            "jdbc:postgresql://db.internal/bookstore?sslmode=require",
            "jdbc:postgresql://db.internal/bookstore",
            "jdbc:mysql://db.internal/bookstore"};
        for (String url : urls) {
            try {
                check(url);
                System.out.println("accepted " + url);
            } catch (IllegalStateException e) {
                System.out.println("refused  " + url + " : " + e.getMessage());
            }
        }
    }
}
