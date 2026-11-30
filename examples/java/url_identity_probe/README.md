# java.net.URL equals and hashCode Resolve Host Names: Why a HashSet of URLs Does DNS Lookups

Author: **Sandeep Belgavi**.

Original teaching example, companion to *java.net.URL equals and hashCode Resolve Host Names: Why a HashSet of URLs Does DNS Lookups* (https://aicassindra.com/blogs/java/java_url_equals_dns_lookup.html).

`src/CountingResolverProvider.java` is an `InetAddressResolverProvider` that answers from a fixed table (two shop hosts share one documentation-range address) and counts lookups; `src/UrlProbe.java` measures `URL.equals`, `URL.hashCode`, a `HashSet<URL>` and the `URI` equivalents with it installed, so no real DNS is used.

## Prerequisites

JDK 18 or newer (the resolver SPI); recorded with JDK 23.0.2 on Windows 11. A POSIX shell for `run.sh`.

## Commands

From this directory:

```text
sh run.sh
```

## Expected output

`expected-jdk23.txt`; `run.sh` compiles, runs and compares (the java.version line excluded). Constructing a URL does no lookup; `shop.equals(help)` resolves both hosts and returns true; a HashSet of shop and help keeps one entry; 50 URLs on 50 hosts cost 50 lookups; URIs cost none.

## Limitations

The JDK caches lookups, so counts depend on what was resolved earlier in the process; real DNS adds latency and failures. All data is synthetic. Views are my own and do not represent any employer, past or present.
