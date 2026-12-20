# constant_inlining

**Author: Sandeep Belgavi**

Companion to the guide *Replacing a JAR Does Not Change the Constants Already Compiled In* on aicassindra.com
(https://aicassindra.com/blogs/java/java_constant_inlining_stale_jar.html).

`InliningCheck.java` compiles a small app against version 1 of a rules library, runs it with version 2, recompiles, and runs it again. It then reads the ConstantValue attributes of both library versions and lists the constants whose value changed.

Files: InliningCheck.java, lib/v1, lib/v2, app, expected_output.txt, .env.example.

## Prerequisites

A JDK, 17 or newer by language level; recorded with JDK 23.0.2. No dependencies.

## Run

```
java InliningCheck.java
javap -c -cp out/app shop.help.Desk
```

## Expected output

```
java 23
compiled with v1, run with v1
  constant   30
  text       Return within 30 days
  boxed      30
  from call  30
  method     30
  20 days    accept
compiled with v1, run with v2 (only the JAR was replaced)
  constant   30
  text       Return within 30 days
  boxed      14
  from call  14
  method     14
  20 days    accept
compiled with v2, run with v2
  constant   14
  text       Return within 14 days
  boxed      14
  from call  14
  method     14
  20 days    refuse
constants whose value differs between v1 and v2: [shop.ReturnRules.NOTICE, shop.ReturnRules.WINDOW_DAYS]
5 checks passed
```

## Tests

The program is its own test. Five checks stop it with an AssertionError: the stale values, the fresh values, the list of changed constants, no difference between a library and itself, and the field names left in the class file.

## Limitations

- Directories of classes stand in for JAR files.
- The detector compares constant values only. A constant that moved to another class shows up as gone.
- Kotlin and Scala constants are not covered.
