# short_reads

**Author: Sandeep Belgavi**

Companion to the guide *Java InputStream.read Can Return Before the Array Is Full* on aicassindra.com
(https://aicassindra.com/blogs/java/java_inputstream_read_short_reads.html).

`ShortReads.java` reads 10,000 bytes from memory, files, gzip data and a slow local socket, with one `read` call and with the methods that wait for all bytes. It also reads two messages with a length in front, once wrongly and once correctly.

All data is synthetic. No secrets are needed; `.env.example` holds no credentials.

Files: ShortReads.java, measured_jdk23.txt, measured_jdk26.txt, .env.example.

## Prerequisites

JDK 17 or newer; recorded with JDK 23.0.2 and 26.0.2.1. No libraries.

## Run

```
java ShortReads.java
```

## Expected output

`measured_jdk23.txt` and `measured_jdk26.txt`, equal except for the version line: one read returns 10,000 bytes from a file and 4,000 from the socket.

## Tests

The program is the check: compare its output with the recorded file. The socket lines depend on timing; the sender pauses 150 ms between pieces of 4,000 bytes.

## Limitations

- One loopback connection on Windows. The size of a short read differs between systems, and a real network can split anywhere.
- TLS streams and channels were not tested.
- The number for gzip data belongs to this input and buffer size.
