#!/usr/bin/env bash
# Author: Sandeep Belgavi. Checks the start-up guard offline, and the four driver versions when PGHOST is set.
# Usage: bash fetch_jars.sh && bash test.sh   (JDK 17+ on PATH)
set -u
cd "$(dirname "$0")"
fail=0
check() { # name, output, expected substring
  if printf '%s' "$2" | grep -qF -- "$3"; then echo "ok   $1"; else echo "FAIL $1: missing '$3'"; fail=1; fi
}
out=$(java -cp jars/postgresql-42.7.15.jar TlsStartupCheck.java 2>&1)
check "guard accepts verify-full"   "$out" "accepted jdbc:postgresql://db.internal/bookstore?sslmode=verify-full"
check "guard refuses ssl=on"        "$out" "refused  jdbc:postgresql://db.internal/bookstore?ssl=on"
check "guard refuses no setting"    "$out" "refused  jdbc:postgresql://db.internal/bookstore : database connection must set"
check "guard refuses other drivers" "$out" "not a PostgreSQL JDBC URL"
if [ -z "${PGHOST:-}" ]; then
  echo "skip server checks: set PGHOST, PGPORT, PGUSER, PGDATABASE for a scratch server without TLS"
  exit $fail
fi
for v in 42.7.14 42.5.6; do
  out=$(java -cp "jars/postgresql-$v.jar" SslSettingsProbe.java 2>&1)
  check "$v ssl=on connects in plaintext"  "$out" "ssl=on -> connected, tls=false"
  check "$v setUrl keeps disable"          "$out" "getSslMode() = disable"
done
for v in 42.7.15 42.5.7; do
  out=$(java -cp "jars/postgresql-$v.jar" SslSettingsProbe.java 2>&1)
  check "$v ssl=on refused"                "$out" "ssl=on -> refused, SQLState 08001: Invalid ssl value: on"
  check "$v ssl=true still verify-full"    "$out" "ssl=true -> refused, SQLState 08004"
  check "$v setUrl applies verify-full"    "$out" "getSslMode() = verify-full"
done
exit $fail
