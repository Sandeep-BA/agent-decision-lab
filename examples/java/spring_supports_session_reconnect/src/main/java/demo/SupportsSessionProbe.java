package demo;

import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import org.hibernate.SessionFactory;
import org.springframework.jdbc.datasource.DriverManagerDataSource;
import org.springframework.orm.jpa.hibernate.HibernateTransactionManager;
import org.springframework.orm.jpa.hibernate.LocalSessionFactoryBuilder;
import org.springframework.transaction.TransactionDefinition;
import org.springframework.transaction.support.TransactionTemplate;

import java.util.ArrayList;
import java.util.List;

/**
 * Reproduces Spring Framework issue 37693 with an original Belgavi's Book Store fixture.
 *
 * Author: Sandeep Belgavi.
 *
 * A read-only PROPAGATION_SUPPORTS scope (no transaction) counts open help-desk cases through
 * SessionFactory.getCurrentSession(), runs a nested PROPAGATION_REQUIRED transaction that records a new
 * case, and then counts again with the same current Session. The same steps run under an outer REQUIRED
 * transaction as the control. On spring-orm 7.1.0 the second count in the SUPPORTS scope fails; on 7.1.1 it
 * sees the committed row.
 */
public final class SupportsSessionProbe {

    @Entity(name = "HelpdeskCase")
    public static class HelpdeskCase {
        @Id
        public String id;
        public String status;

        public HelpdeskCase() {
        }

        public HelpdeskCase(String id, String status) {
            this.id = id;
            this.status = status;
        }
    }

    /** One scenario's observable result. */
    public record Outcome(String scenario, List<String> steps, String error) {
        public boolean passed() {
            return error == null;
        }

        @Override
        public String toString() {
            return String.format("%-9s steps=%s error=%s", scenario, steps, error == null ? "none" : error);
        }
    }

    private SupportsSessionProbe() {
    }

    static SessionFactory sessionFactory(String dbName) {
        DriverManagerDataSource ds = new DriverManagerDataSource("jdbc:h2:mem:" + dbName + ";DB_CLOSE_DELAY=-1", "sa", "");
        LocalSessionFactoryBuilder b = new LocalSessionFactoryBuilder(ds);
        b.addAnnotatedClasses(HelpdeskCase.class);
        b.setProperty("hibernate.hbm2ddl.auto", "create-drop");
        b.setProperty("hibernate.show_sql", "false");
        return b.buildSessionFactory();
    }

    static long openCases(SessionFactory sf) {
        return sf.getCurrentSession()
                .createSelectionQuery("select count(c) from HelpdeskCase c where c.status = 'open'", Long.class)
                .getSingleResult();
    }

    /** Runs count, nested REQUIRED insert, count inside an outer scope with the given propagation. */
    public static Outcome run(String scenario, int outerPropagation) {
        SessionFactory sf = sessionFactory(scenario);
        HibernateTransactionManager tm = new HibernateTransactionManager(sf);
        TransactionTemplate required = new TransactionTemplate(tm);
        required.setPropagationBehavior(TransactionDefinition.PROPAGATION_REQUIRES_NEW);
        required.executeWithoutResult(s -> sf.getCurrentSession().persist(new HelpdeskCase("CASE-4101", "open")));

        TransactionTemplate outer = new TransactionTemplate(tm);
        outer.setPropagationBehavior(outerPropagation);
        outer.setReadOnly(outerPropagation == TransactionDefinition.PROPAGATION_SUPPORTS);
        TransactionTemplate nested = new TransactionTemplate(tm);
        nested.setPropagationBehavior(TransactionDefinition.PROPAGATION_REQUIRED);

        List<String> steps = new ArrayList<>();
        String error = null;
        try {
            outer.executeWithoutResult(s -> {
                steps.add("before=" + openCases(sf));
                nested.executeWithoutResult(n -> sf.getCurrentSession().persist(new HelpdeskCase("CASE-4102", "open")));
                steps.add("nested=committed");
                steps.add("after=" + openCases(sf));
            });
        } catch (RuntimeException e) {
            error = e.getClass().getSimpleName();
        } finally {
            sf.close();
        }
        return new Outcome(scenario, steps, error);
    }

    public static void main(String[] args) {
        System.out.println("spring-orm " + org.springframework.core.SpringVersion.getVersion());
        System.out.println(run("required", TransactionDefinition.PROPAGATION_REQUIRED));
        System.out.println(run("supports", TransactionDefinition.PROPAGATION_SUPPORTS));
    }
}
