// pgjdbc batch insert probe. Author: Sandeep Belgavi.
// Synthetic book-order rows. Run only against a DISPOSABLE PostgreSQL: it drops and creates order_line.
import java.sql.*;
import java.util.*;

public class BatchProbe {
    static final String URL = System.getenv().getOrDefault("PGJDBC_URL", "jdbc:postgresql://127.0.0.1:5432/scratch?user=postgres");

    static String run(boolean rewrite, boolean autoCommit, int rows, int dupAt) throws Exception {
        try (Connection c = DriverManager.getConnection(URL + "&reWriteBatchedInserts=" + rewrite)) {
            try (Statement s = c.createStatement()) {
                s.execute("drop table if exists order_line");
                s.execute("create table order_line(id int primary key, order_ref text, qty int)");
                s.execute("select pg_stat_reset()");
                s.execute("set application_name='probe_" + rewrite + "_" + autoCommit + "'");
            }
            c.setAutoCommit(autoCommit);
            String result;
            try (PreparedStatement ps = c.prepareStatement("insert into order_line(id, order_ref, qty) values (?, ?, ?)")) {
                for (int i = 1; i <= rows; i++) {
                    int id = (dupAt > 0 && i == dupAt) ? 1 : i;   // duplicate primary key at row dupAt
                    ps.setInt(1, id); ps.setString(2, "ORD-" + (1000 + i)); ps.setInt(3, 1 + i % 3);
                    ps.addBatch();
                }
                try {
                    int[] counts = ps.executeBatch();
                    if (!autoCommit) c.commit();
                    result = "ok counts.length=" + counts.length + " distinct=" + new TreeSet<>(Arrays.stream(counts).boxed().toList());
                } catch (BatchUpdateException e) {
                    int[] counts = e.getUpdateCounts();
                    long failed = Arrays.stream(counts).filter(x -> x == Statement.EXECUTE_FAILED).count();
                    long ok = Arrays.stream(counts).filter(x -> x >= 0 || x == Statement.SUCCESS_NO_INFO).count();
                    result = "BatchUpdateException counts.length=" + counts.length + " okOrNoInfo=" + ok + " EXECUTE_FAILED=" + failed
                        + " distinct=" + new TreeSet<>(Arrays.stream(counts).boxed().toList())
                        + " msg=" + e.getMessage().split("\n")[0].replaceAll("Batch entry (\\d+).*", "Batch entry $1 ...");
                    if (!autoCommit) c.rollback();
                }
            }
            c.setAutoCommit(true);
            try (Statement s = c.createStatement(); ResultSet r = s.executeQuery("select count(*) from order_line")) {
                r.next();
                result += " rowsAfter=" + r.getLong(1);
            }
            return result;
        }
    }

    public static void main(String[] a) throws Exception {
        System.out.println("driver=" + org.postgresql.util.DriverInfo.DRIVER_FULL_NAME + " java=" + System.getProperty("java.version"));
        for (boolean rw : new boolean[]{false, true}) {
            System.out.println("rewrite=" + rw + " clean 1000 rows autocommit=false: " + run(rw, false, 1000, 0));
            System.out.println("rewrite=" + rw + " dup at 500 autocommit=false:    " + run(rw, false, 1000, 500));
            System.out.println("rewrite=" + rw + " dup at 500 autocommit=true:     " + run(rw, true, 1000, 500));
        }
    }
}
