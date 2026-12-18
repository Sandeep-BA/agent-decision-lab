# spring_supports_session_reconnect

**Author: Sandeep Belgavi**

Companion to the guide *Spring 7.1.1: A Hibernate Session in a SUPPORTS Scope Lost Its Connection After a Nested REQUIRED Transaction* on aicassindra.com
(https://aicassindra.com/blogs/java/spring_7_1_1_supports_session_nested_required.html).

`SupportsSessionProbe` uses Spring's native Hibernate support (LocalSessionFactoryBuilder, HibernateTransactionManager, SessionFactory.getCurrentSession) with an in-memory H2 database. Inside an outer scope it counts open help-desk cases, runs a nested PROPAGATION_REQUIRED transaction that records a new case, and counts again. With an outer REQUIRED transaction both versions work; with an outer read-only SUPPORTS scope spring-orm 7.1.0 fails the second count with a NullPointerException and 7.1.1 returns 2.

Files: pom.xml, src/main/java/demo/SupportsSessionProbe.java, src/test/java/demo/SupportsSessionProbeTest.java, expected_output.txt, .env.example.

## Prerequisites

JDK 17 or newer and Maven 3.9 (recorded with JDK 23.0.2 and Maven 3.9.12). Dependencies are pinned in pom.xml: Hibernate ORM 7.4.18.Final, H2 2.4.240, JUnit 6.1.3; spring-orm defaults to 7.1.1 and can be overridden.

## Run

```
mvn -q compile exec:java
mvn -q compile exec:java -Dspring.version=7.1.0
mvn test
mvn test -Dspring.version=7.1.0
```

## Expected output

```
spring-orm 7.1.1
required  steps=[before=1, nested=committed, after=2] error=none
supports  steps=[before=1, nested=committed, after=2] error=none
spring-orm 7.1.0
required  steps=[before=1, nested=committed, after=2] error=none
supports  steps=[before=1, nested=committed] error=NullPointerException
```

## Tests

Three JUnit tests. All pass on spring-orm 7.1.1. On 7.1.0, supportsScopeKeepsAUsableSessionAfterNestedRequired fails as expected with the NullPointerException, which is the bug.

## Limitations

- Only the native Hibernate SessionFactory path (SpringSessionContext) is exercised; JPA EntityManager code is not affected by this change and is not tested.
- H2 in memory; no connection pool.
- Spring 7.0.12 carries the same fix but was not run here.
