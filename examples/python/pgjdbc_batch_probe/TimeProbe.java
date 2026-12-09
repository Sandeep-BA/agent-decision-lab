// Loopback timing of pgjdbc batch inserts, rewrite off vs on. Author: Sandeep Belgavi. Synthetic rows.
// Run only against a DISPOSABLE PostgreSQL: it drops and creates order_line.
import java.sql.*;
public class TimeProbe {
    public static void main(String[] a) throws Exception {
        int rows = 20000;
        for (int round = 0; round < 6; round++) for (boolean rw : new boolean[]{false, true}) {
            try (Connection c = DriverManager.getConnection(System.getenv().getOrDefault("PGJDBC_URL", "jdbc:postgresql://127.0.0.1:5432/scratch?user=postgres") + "&reWriteBatchedInserts=" + rw)) {
                try (Statement s = c.createStatement()) { s.execute("drop table if exists order_line"); s.execute("create table order_line(id int primary key, order_ref text, qty int)"); }
                c.setAutoCommit(false);
                long t0 = System.nanoTime();
                try (PreparedStatement ps = c.prepareStatement("insert into order_line(id, order_ref, qty) values (?, ?, ?)")) {
                    for (int i = 1; i <= rows; i++) { ps.setInt(1, i); ps.setString(2, "ORD-" + i); ps.setInt(3, 1 + i % 3); ps.addBatch(); }
                    ps.executeBatch();
                }
                c.commit();
                long ms = (System.nanoTime() - t0) / 1_000_000;
                if (round > 0) System.out.println("rewrite=" + rw + " rows=" + rows + " ms=" + ms);
            }
        }
    }
}
