# netty_expect_probe

**Author: Sandeep Belgavi**

Companion to the guide *Netty 4.2.22: A Rejected Expect Body Parsed as a Request, and :authority Userinfo Forwarded as
Host* on aicassindra.com (https://aicassindra.com/blogs/java/netty_4_2_22_expect_smuggling_authority_host.html).

- `ExpectProbe.java`: a local probe on Netty's `EmbeddedChannel` (no sockets). Scenarios A to C send a `POST` with an
  `Expect` header that the aggregator rejects, and a body that contains a complete `GET /admin` request. The probe
  records the response, whether it says `Connection: close`, whether the hidden request reached the next handler and
  whether the channel stayed open. Scenario D converts HTTP/2 headers whose `:authority` contains userinfo to HTTP/1.
- `get_jars.py`: downloads the nine Netty jars for a version from Maven Central and checks each against its `.sha1`.
- `classify.py`: turns probe output into a verdict per version. `recorded/` holds the output from December 9, 2026.

## Prerequisites

- Python 3.11 or newer, standard library only, for `classify.py`, `get_jars.py` and the tests.
- To rerun the probe: a JDK 17 or newer (recorded with JDK 23) and network access to Maven Central once.

## Run

```
python classify.py
python -m unittest -v

python get_jars.py 4.2.21.Final 4.2.22.Final
java -cp "jars/4.2.21.Final/*" ExpectProbe.java > old.txt
java -cp "jars/4.2.22.Final/*" ExpectProbe.java > new.txt
python classify.py old.txt new.txt
```

On Windows PowerShell use the same commands; the quoted classpath wildcard works there too.

| Scenario | 4.2.21.Final | 4.2.22.Final |
| --- | --- | --- |
| A: `100-continue`, body over the limit | 413, `GET /admin` delivered | 413, nothing delivered |
| B: unsupported `Expect` value | 417, `GET /admin` delivered | 417, nothing delivered |
| C: `closeOnExpectationFailed=true` | 413 without `Connection: close`, `GET /admin` delivered, then closed | 413 with `Connection: close`, nothing delivered |
| D: `:authority` with userinfo | `Host: returns.example@other.example` | `StreamException` |

In 4.2.22, A and B also throw `PrematureChannelClosureException` when the test finishes the channel; the probe records it.

## Limitations

- `EmbeddedChannel` tests the codec in isolation. A real server, a proxy in front of it and connection reuse decide
  whether a delivered request is exploitable; the advisories describe that context.
- Only the two advisories named above are probed; 4.2.22 fixes others too.
- `jars/` is downloaded on demand and not committed.
