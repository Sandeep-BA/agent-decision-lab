# spring_binding_depth

**Author: Sandeep Belgavi**

Companion to the guide *Spring Framework 7.1.1 Lowers the Nesting Depth for Data Binding* on aicassindra.com
(https://aicassindra.com/blogs/security/spring_7_1_1_data_binding_nesting_depth.html).

`BindingDepth.java` binds property paths of growing depth with `DataBinder` and `WebDataBinder` of the Spring jars on the class path and reports whether each value was bound, dropped or rejected. `pom.xml` only fetches the jars for one version.

Files: BindingDepth.java, pom.xml, expected_output.txt, .env.example.

## Prerequisites

JDK 17 or newer and Maven 3.9 to fetch the jars; recorded with JDK 23.0.2 on Windows 11 and Spring Framework 7.1.0 and 7.1.1. The `lib-*` folders are created locally and are not committed.

## Run

```
mvn -q dependency:copy-dependencies -Dspring.version=7.1.1 -DoutputDirectory=lib-7.1.1
java -cp "lib-7.1.1/*" BindingDepth.java
java -cp "lib-7.1.1/*" BindingDepth.java --check
mvn -q dependency:copy-dependencies -Dspring.version=7.1.0 -DoutputDirectory=lib-7.1.0
java -cp "lib-7.1.0/*" BindingDepth.java --check
```

## Expected output

```
spring 7.1.0, java 23.0.2
default maxNestedPathDepth: DataBinder 100, WebDataBinder 100
path with   2 dots: DataBinder bound depth 2              WebDataBinder bound depth 2
path with   5 dots: DataBinder bound depth 5              WebDataBinder bound depth 5
path with   6 dots: DataBinder bound depth 6              WebDataBinder bound depth 6
path with 100 dots: DataBinder bound depth 100            WebDataBinder bound depth 100
path with 101 dots: DataBinder ignored                    WebDataBinder ignored
help-desk path with 4 dots on WebDataBinder: bound South
WebDataBinder with limit 10, 6 dots: bound depth 6
spring 7.1.1, java 23.0.2
default maxNestedPathDepth: DataBinder 100, WebDataBinder 5
path with   2 dots: DataBinder bound depth 2              WebDataBinder bound depth 2
path with   5 dots: DataBinder bound depth 5              WebDataBinder bound depth 5
path with   6 dots: DataBinder bound depth 6              WebDataBinder rejected PropertyPathDepthExceededException
path with 100 dots: DataBinder bound depth 100            WebDataBinder rejected PropertyPathDepthExceededException
path with 101 dots: DataBinder rejected PropertyPathDepthExceededException WebDataBinder rejected PropertyPathDepthExceededException
help-desk path with 4 dots on WebDataBinder: bound South
WebDataBinder with limit 10, 6 dots: bound depth 6
```

## Tests

`--check` asserts the outcomes for the version on the class path: 6 checks on 7.1.0 and 7 on 7.1.1, including the default limits, the rejected 6-dot web path, the 4-dot help-desk path and a raised limit.

## Limitations

- DataBinder and WebDataBinder are called directly; no Spring MVC application runs, so the mapping to 400 Bad Request is taken from issue 37844.
- Constructor binding is not measured.
- JSON request bodies are not bound this way.
