# micronaut_encoded_slash

**Author: Sandeep Belgavi**

Companion to the guide *Micronaut 5.3.3 Refuses an Encoded Slash in a Single-Segment Route Variable* on aicassindra.com
(https://aicassindra.com/blogs/java/micronaut_5_3_3_encoded_slash_route_variables.html).

`MatcherProbe.java` runs Micronaut's URI template matcher from micronaut-http 5.3.2 and 5.3.3 against paths such as `/files/a%2Fb` and `/stores/geetha%2Fcases%2FCASE-1601/cases/CASE-1602`. In 5.3.2 a single-segment variable matched a value containing an encoded slash; 5.3.3 refuses it, while `{path:.+}` still matches. `measured_matcher.txt` is the recorded output. `SegmentGuard.java` is a JDK-only check you can run before routing on any version: it refuses `%2F`, `%5C` and dot segments in the path.

All data is synthetic. No secrets are needed; `.env.example` holds no credentials.

Files: MatcherProbe.java, SegmentGuard.java, measured_matcher.txt, pom-5.3.2.xml, pom-5.3.3.xml, expected_output.txt, .env.example.

## Prerequisites

JDK 17 or newer (recorded with Temurin 25.0.5.1) and Maven 3.9 to resolve the micronaut-http jars for the probe. SegmentGuard needs the JDK only.

## Run

```
java SegmentGuard.java
mvn -q -f pom-5.3.3.xml dependency:build-classpath -Dmdep.outputFile=cp-5.3.3.txt
java -cp "$(cat cp-5.3.3.txt)" MatcherProbe.java
mvn -q -f pom-5.3.2.xml dependency:build-classpath -Dmdep.outputFile=cp-5.3.2.txt
java -cp "$(cat cp-5.3.2.txt)" MatcherProbe.java
```

## Expected output

See `expected_output.txt` for SegmentGuard (eight checks, `all checks passed`) and `measured_matcher.txt` for the matcher on both versions.

## Tests

SegmentGuard runs its own eight assertions and exits non-zero on any failure. The matcher probe prints MATCH or no match per template and path; compare it with `measured_matcher.txt`.

## Limitations

- Matcher level only. A full Netty server, filters and the security module were not started, so server-side dot-segment handling was not measured.
- SegmentGuard also refuses legitimate encoded slashes meant for `{path:.+}` routes; exempt those routes explicitly if you have them.
- Two patch versions compared; 5.2.26 behaviour is taken from the PR description, not run here.
