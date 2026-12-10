#!/bin/sh
# CN-only versus SAN certificate probe for curl 8.23.0 and 8.24.0 (LibreSSL builds). Author: Sandeep Belgavi.

export MSYS_NO_PATHCONV=1
cd "$(dirname "$0")"
PY=${PY:-python3}
# Two curl binaries to compare; defaults are the curl.se Windows builds unpacked next to this script.
CURL_OLD=${CURL_OLD:-./curl-8.23.0_3-win64-mingw/bin/curl.exe}
CURL_NEW=${CURL_NEW:-./curl-8.24.0_1-win64-mingw/bin/curl.exe}
mkdir -p pki && cd pki
openssl req -x509 -newkey rsa:2048 -nodes -keyout ca.key -out ca.pem -days 2 -subj "/CN=Probe Test CA" -addext "basicConstraints=critical,CA:TRUE" -addext "keyUsage=critical,keyCertSign" 2>/dev/null
for kind in cnonly san; do
  openssl req -newkey rsa:2048 -nodes -keyout $kind.key -out $kind.csr -subj "/CN=localhost" 2>/dev/null
  if [ $kind = san ]; then printf "subjectAltName=DNS:localhost\nbasicConstraints=CA:FALSE\n" > ext.cnf; else printf "basicConstraints=CA:FALSE\n" > ext.cnf; fi
  openssl x509 -req -in $kind.csr -CA ca.pem -CAkey ca.key -CAcreateserial -out $kind.pem -days 2 -extfile ext.cnf 2>/dev/null
done
cd ..
for kind in cnonly san; do
  $PY -c "
import ssl,http.server,threading,sys
ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);ctx.load_cert_chain('pki/$kind.pem','pki/$kind.key')
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(s):
        s.send_response(200);s.send_header('Content-Length','2');s.end_headers();s.wfile.write(b'ok')
    def log_message(s,*a):pass
srv=http.server.HTTPServer(('127.0.0.1',18443),H);srv.socket=ctx.wrap_socket(srv.socket,server_side=True)
t=threading.Timer(12,srv.shutdown);t.start();srv.serve_forever()
" &
  sleep 2
  for c in "$CURL_OLD" "$CURL_NEW"; do
    v=$("$c" -V | head -1 | cut -d' ' -f2)
    out=$("$c" -sS --cacert pki/ca.pem https://localhost:18443/ 2>&1; echo " exit=$?")
    echo "cert=$kind curl=$v -> $out"
  done
  wait
done
