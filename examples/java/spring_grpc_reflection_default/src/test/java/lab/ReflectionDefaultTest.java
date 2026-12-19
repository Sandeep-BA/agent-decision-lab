package lab;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.SpringBootVersion;
import org.springframework.context.ConfigurableApplicationContext;
import org.springframework.grpc.server.lifecycle.GrpcServerLifecycle;

/** Starts a real server on a loopback port and asks it what it serves. Author: Sandeep Belgavi. */
class ReflectionDefaultTest {
    record Answer(String reflection, String call) {}

    static Answer ask(String... properties) throws Exception {
        String[] args = new String[properties.length + 2];
        args[0] = "--spring.grpc.server.port=0";
        args[1] = "--spring.grpc.server.address=127.0.0.1";
        System.arraycopy(properties, 0, args, 2, properties.length);
        try (ConfigurableApplicationContext ctx = SpringApplication.run(HelpDeskApp.class, args)) {
            int port = ctx.getBean(GrpcServerLifecycle.class).getPort();
            Answer a = new Answer(ReflectionProbe.services(port), ReflectionProbe.status(port, "CASE-410"));
            System.out.println("RESULT boot=" + SpringBootVersion.getVersion() + " "
                + (properties.length == 0 ? "(defaults)" : String.join(" ", properties)) + " -> " + a);
            return a;
        }
    }

    @Test
    void reflectionIsOffByDefaultAndOrdinaryCallsStillWork() throws Exception {
        Answer a = ask();
        assertEquals("CASE-410 open", a.call());
        assertEquals("UNIMPLEMENTED", a.reflection());
    }

    @Test
    void reflectionCanBeTurnedOn() throws Exception {
        Answer a = ask("--spring.grpc.server.reflection.enabled=true");
        assertTrue(a.reflection().contains("grpc.health.v1.Health"), a.reflection());
        // Only services that carry a protobuf descriptor are listed; the hand-written one is served but not shown.
        assertFalse(a.reflection().contains("bookstore.CaseService"), a.reflection());
    }

    @Test
    void reflectionCanBeTurnedOffOnEveryVersion() throws Exception {
        assertEquals("UNIMPLEMENTED", ask("--spring.grpc.server.reflection.enabled=false").reflection());
    }
}
