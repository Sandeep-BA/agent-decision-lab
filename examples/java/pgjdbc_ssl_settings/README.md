# pgjdbc_ssl_settings

**Author: Sandeep Belgavi**

Companion to the guide *pgjdbc 42.7.15, 42.5.7 and 42.2.30: ssl=on Never Required TLS, and Now It Fails* on aicassindra.com
(https://aicassindra.com/blogs/databases/pgjdbc_42_7_15_connection_settings_ssl.html).

pgjdbc advisory GHSA-3mrw-838h-x9j9 (CVE-2026-134845) describes settings that asked for TLS but gave `sslmode=prefer`. `SslSettingsProbe.java` connects with eight `ssl`/`sslmode` settings and with the `setSslMode(...)` then `setUrl(...)` DataSource sequence, against a local PostgreSQL server that does not offer TLS. Such a server stands in for an attacker who refuses TLS: any setting that connects here would also connect through that attacker. `TlsStartupCheck.java` is the start-up guard from the guide. It parses the URL with `org.postgresql.Driver.parseURL` and accepts only `sslmode=verify-full` or `verify-ca`.

Files: SslSettingsProbe.java, TlsStartupCheck.java, fetch_jars.sh, test.sh, recorded_output.txt, recorded_startup_check.txt, .env.example, .gitignore.

## Prerequisites

- JDK 17 or newer (single-file source launcher); recorded with JDK 23.0.2 on Windows 11.
- `bash`, `curl` and `sha1sum` for `fetch_jars.sh`, which downloads pgjdbc 42.7.14, 42.7.15, 42.5.6 and 42.5.7 from Maven Central into `jars/` and checks the pinned sha1 of each.
- For the probe: a scratch PostgreSQL server without TLS and with trust authentication for the user in `.env.example`. Recorded against PostgreSQL 18.4. No password is read.

## Run

```
bash fetch_jars.sh
export PGHOST=127.0.0.1 PGPORT=5432 PGUSER=postgres PGDATABASE=postgres
java -cp jars/postgresql-42.7.14.jar SslSettingsProbe.java
java -cp jars/postgresql-42.7.15.jar SslSettingsProbe.java
java -cp jars/postgresql-42.7.15.jar TlsStartupCheck.java
bash test.sh
```

## Expected results

From `recorded_output.txt`:

| Setting | 42.7.14 and 42.5.6 | 42.7.15 and 42.5.7 |
| --- | --- | --- |
| `ssl=on`, `ssl=1`, `ssl=require`, `ssl=verify-full` | connected, tls=false | refused, 08001 Invalid ssl value |
| `ssl=true`, `sslmode=require` | refused, 08004 | refused, 08004 |
| `ssl=false`, no property | connected, tls=false | connected, tls=false |
| `setSslMode("disable")` then `setUrl(...sslmode=verify-full)` | getSslMode() = disable, connected without TLS | verify-full, refused 08004 |

`recorded_startup_check.txt`: the guard accepts `verify-full` and `verify-ca` and refuses `ssl=on`, `ssl=true`, `sslmode=require`, a missing setting and a non-PostgreSQL URL.

## Tests

`test.sh` checks the guard offline with four assertions. When `PGHOST` is set, it runs the probe on all four versions and checks ten more lines.

## Limitations

- The server has no TLS at all, so this shows whether a setting requires TLS. It does not test certificate checking against a real CA.
- The `service` in Properties path of the advisory needs a `pg_service.conf` file and is not covered.
- 42.2.30 is not probed here; its release backports the same `ssl` change.
