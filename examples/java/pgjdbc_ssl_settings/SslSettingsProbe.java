import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.sql.Statement;
import java.util.Properties;
import org.postgresql.ds.PGSimpleDataSource;

/**
 * How one pgjdbc version treats TLS settings against a server that refuses TLS. Author: Sandeep Belgavi.
 *
 * <p>Point it at a local PostgreSQL without TLS, which stands in for a network attacker who refuses TLS.
 * A setting that "connects, tls=false" here would also connect through such an attacker. Host, port, user
 * and database come from PGHOST, PGPORT, PGUSER and PGDATABASE; no password is read or needed (use trust
 * authentication on a scratch server).
 */
public class SslSettingsProbe {
    static String env(String name, String dflt) {
        String v = System.getenv(name);
        return v == null || v.isEmpty() ? dflt : v;
    }

    public static void main(String[] args) {
        String base = "jdbc:postgresql://" + env("PGHOST", "127.0.0.1") + ":" + env("PGPORT", "5432") + "/" + env("PGDATABASE", "postgres");
        String user = env("PGUSER", "postgres");
        System.out.println("driver " + org.postgresql.util.DriverInfo.DRIVER_VERSION);
        String[][] cases = {
            {"ssl=on", "?ssl=on"}, {"ssl=1", "?ssl=1"}, {"ssl=require", "?ssl=require"},
            {"ssl=verify-full", "?ssl=verify-full"}, {"ssl=true", "?ssl=true"}, {"ssl=false", "?ssl=false"},
            {"sslmode=require", "?sslmode=require"}, {"no ssl property", ""}};
        for (String[] c : cases) {
            Properties p = new Properties();
            p.setProperty("user", user);
            p.setProperty("connectTimeout", "5");
            String result;
            try (Connection conn = DriverManager.getConnection(base + c[1], p)) {
                result = "connected, tls=" + tls(conn);
            } catch (SQLException e) {
                result = refused(e);
            }
            System.out.println(c[0] + " -> " + result);
        }
        PGSimpleDataSource ds = new PGSimpleDataSource();
        ds.setUser(user);
        ds.setSslMode("disable");
        ds.setUrl(base + "?sslmode=verify-full");
        System.out.println("setSslMode(disable) then setUrl(sslmode=verify-full): getSslMode() = " + ds.getSslMode());
        try (Connection conn = ds.getConnection()) {
            System.out.println("setUrl case -> connected, tls=" + tls(conn));
        } catch (SQLException e) {
            System.out.println("setUrl case -> " + refused(e));
        }
    }

    static boolean tls(Connection conn) throws SQLException {
        try (Statement st = conn.createStatement();
             ResultSet rs = st.executeQuery("select ssl from pg_stat_ssl where pid = pg_backend_pid()")) {
            rs.next();
            return rs.getBoolean(1);
        }
    }

    static String refused(SQLException e) {
        return "refused, SQLState " + e.getSQLState() + ": " + String.valueOf(e.getMessage()).split("\n")[0];
    }
}
