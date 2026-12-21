# serialversionuid_drift

**Author: Sandeep Belgavi**

Companion to the guide *Adding a Method Changed the Default serialVersionUID* on aicassindra.com
(https://aicassindra.com/blogs/java/java_default_serialversionuid_invalidclass.html).

`UidDrift.java` compiles nine versions of one serializable class in memory, each into its own class loader, writes one object with the original version and one with a version that pins 1L, and reads both streams with every version.

Files: UidDrift.java, expected_output.txt, .env.example.

## Prerequisites

JDK 17 or newer with the compiler module (a full JDK, not a JRE); recorded with JDK 23.0.2 on Windows 11. No build tool and no dependencies.

## Run

```
java UidDrift.java
java UidDrift.java --check
```

## Expected output

```
java 23.0.2
version of ReturnRequest                           serialVersionUID  bytes written by A       bytes written by E
A  original                                    -8831607901976449183  read ReturnRequest       InvalidClassException
B  adds a method                                3112076674770805889  InvalidClassException    InvalidClassException
C  adds a field                                 -738671243365259542  InvalidClassException    InvalidClassException
D  pins the UID, then adds a method                               1  InvalidClassException    read ReturnRequest
E  pins the UID, original shape                                   1  InvalidClassException    read ReturnRequest
F  pins the old computed UID, adds a method    -8831607901976449183  read ReturnRequest       InvalidClassException
G  only reorders the methods                   -5755983405019576027  InvalidClassException    InvalidClassException
H  same as G, other order                      -5755983405019576027  InvalidClassException    InvalidClassException
I  pins the old computed UID, adds a field     -8831607901976449183  read ReturnRequest, reason=null InvalidClassException
```

## Tests

`--check` asserts nine outcomes: the new UID after adding a method or a field, pinned values that read each other but not the original, the old computed value that keeps the original readable, method order that does not matter, and a new field that reads as null.

## Limitations

- The computed values depend on the exact class shape and may differ between compilers.
- Only default serialization is shown; readObject hooks are discussed in the guide.
- No deserialization filter is configured here; never read untrusted streams this way.
