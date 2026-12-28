# httpclient_body_timeout

**Author: Sandeep Belgavi**

Companion to the guide *Java HttpClient Timeout: JDK 26 Now Covers the Response Body* on aicassindra.com
(https://aicassindra.com/blogs/java/java_httpclient_timeout_response_body.html).

`BodyTimeout.java` starts a local server that sends the headers at once and the body over three seconds, and calls it in nine ways with a limit of one second. It prints when the call ended and whether the server could send the whole body.

All data is synthetic. No secrets are needed; `.env.example` holds no credentials.

Files: BodyTimeout.java, measured_jdk23.txt, measured_jdk26.txt, .env.example.

## Prerequisites

JDK 17 or newer; recorded with JDK 23.0.2 and 26.0.2.1. No libraries.

## Run

```
java BodyTimeout.java
```

## Expected output

`measured_jdk23.txt` and `measured_jdk26.txt`. With JDK 23 the calls with a request timeout return the whole body after about three seconds; with JDK 26 they fail after one second.

## Tests

The program is the check: compare its output with the recorded file for your JDK. Times are rounded to 100 ms and can differ by a few hundred.

## Limitations

- One local HTTP/1.1 connection per call; HTTP/2, TLS and proxies were not tested.
- JDK 24 and 25 were not run.
- The server notices a closed connection only at its next write.
