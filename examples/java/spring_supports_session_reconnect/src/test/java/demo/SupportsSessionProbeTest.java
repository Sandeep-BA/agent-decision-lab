package demo;

import org.junit.jupiter.api.Test;
import org.springframework.transaction.TransactionDefinition;

import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

/** Author: Sandeep Belgavi. Expected outcomes on a fixed spring-orm (7.1.1 or 7.0.12 and later). */
class SupportsSessionProbeTest {

    @Test
    void requiredOuterScopeSeesNestedCommit() {
        SupportsSessionProbe.Outcome o = SupportsSessionProbe.run("t_required", TransactionDefinition.PROPAGATION_REQUIRED);
        assertNull(o.error());
        // The outer REQUIRED transaction joins the nested one, so the new row is visible to its second count.
        assertEquals(List.of("before=1", "nested=committed", "after=2"), o.steps());
    }

    @Test
    void supportsScopeKeepsAUsableSessionAfterNestedRequired() {
        SupportsSessionProbe.Outcome o = SupportsSessionProbe.run("t_supports", TransactionDefinition.PROPAGATION_SUPPORTS);
        assertNull(o.error(), "the SUPPORTS-scope Session lost its JDBC connection: spring-orm is older than the fix");
        assertEquals(List.of("before=1", "nested=committed", "after=2"), o.steps());
    }

    @Test
    void fixtureStartsWithOneOpenCase() {
        SupportsSessionProbe.Outcome o = SupportsSessionProbe.run("t_fixture", TransactionDefinition.PROPAGATION_REQUIRED);
        assertTrue(o.steps().get(0).equals("before=1"));
    }
}
