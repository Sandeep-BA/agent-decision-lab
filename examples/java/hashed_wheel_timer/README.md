# hashed_wheel_timer

**Author: Sandeep Belgavi**

Companion to the guide *Hashed Timing Wheels: Tick, Slots and What One Slow Callback Does* on aicassindra.com
(https://aicassindra.com/blogs/threading/hashed_timing_wheel_timers.html).

`WheelProbe.java` measures how late timers fire on Netty's `HashedWheelTimer` with two tick lengths, what a 400 ms sleep in one callback does to the others, and what happens to 100,000 cancelled timers there and in `ScheduledThreadPoolExecutor`. The model is in `examples/python/timing_wheel`.

All data is synthetic. No secrets are needed; `.env.example` holds no credentials.

Files: WheelProbe.java, measured_wheel.txt, .env.example.

## Prerequisites

JDK 21 or newer (recorded with JDK 23.0.2) and `netty-common-4.2.22.Final.jar` from Maven Central, SHA-1 `63cdac8de24cdd949b7afc53a25fc43d7fed8fbb`.

## Run

```
curl -O https://repo1.maven.org/maven2/io/netty/netty-common/4.2.22.Final/netty-common-4.2.22.Final.jar
java -cp netty-common-4.2.22.Final.jar WheelProbe.java
```

## Expected output

`measured_wheel.txt`. Your numbers will differ by a few milliseconds; the pattern should not.

## Tests

The recorded output is checked by `examples/python/timing_wheel/test_wheel.py`, which compares it with the model.

## Limitations

- One laptop, a few timers per run, no load. This is not a benchmark of Netty or the JDK.
- The count right after cancelling depends on when the worker thread last ran.
- Memory use was not measured.
