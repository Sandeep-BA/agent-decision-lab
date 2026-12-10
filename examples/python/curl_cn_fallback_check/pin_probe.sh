#!/bin/sh
# Pin the server key for one host while name verification cannot pass: --insecure plus --pinnedpubkey. Author: Sandeep Belgavi.
# Run cn_probe.sh first; it creates pki/. Needs openssl on PATH.
export MSYS_NO_PATHCONV=1
cd "$(dirname "$0")"
PY=${PY:-python3}
C=${CURL_NEW:-./curl-8.24.0_1-win64-mingw/bin/curl.exe}
openssl x509 -in pki/cnonly.pem -pubkey -noout | openssl pkey -pubin -outform der | openssl dgst -sha256 -binary | openssl enc -base64 > pki/pin_good.txt
openssl x509 -in pki/san.pem -pubkey -noout | openssl pkey -pubin -outform der | openssl dgst -sha256 -binary | openssl enc -base64 > pki/pin_bad.txt
$PY -c "
import ssl,http.server,threading
ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);ctx.load_cert_chain('pki/cnonly.pem','pki/cnonly.key')
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(s):
        s.send_response(200);s.send_header('Content-Length','2');s.end_headers();s.wfile.write(b'ok')
    def log_message(s,*a):pass
srv=http.server.HTTPServer(('127.0.0.1',18444),H);srv.socket=ctx.wrap_socket(srv.socket,server_side=True)
t=threading.Timer(10,srv.shutdown);t.start();srv.serve_forever()
" &
sleep 2
echo "pinned only, right key: $($C -sS --cacert pki/ca.pem --pinnedpubkey "sha256//$(cat pki/pin_good.txt)" https://localhost:18444/ 2>&1 | head -1)"
echo "insecure+pin right key: $($C -sS -k --pinnedpubkey "sha256//$(cat pki/pin_good.txt)" https://localhost:18444/ 2>&1 | head -1)"
echo "insecure+pin wrong key: $($C -sS -k --pinnedpubkey "sha256//$(cat pki/pin_bad.txt)" https://localhost:18444/ 2>&1 | head -1)"
wait
