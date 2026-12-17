// Author: Sandeep Belgavi. Capture the first TLS record a client sends and decode its size and key shares.
// Local only: a raw TCP listener on 127.0.0.1 records the ClientHello and closes; no real server or network.
'use strict';
const net = require('net'), tls = require('tls');
const GROUPS = { 0x001d: 'X25519', 0x0017: 'secp256r1', 0x0018: 'secp384r1', 0x0019: 'secp521r1', 0x001e: 'X448', 0x11ec: 'X25519MLKEM768', 0x11eb: 'SecP256r1MLKEM768', 0x11ed: 'SecP384r1MLKEM1024', 0x0100: 'ffdhe2048', 0x0101: 'ffdhe3072', 0x0200: 'MLKEM512', 0x0201: 'MLKEM768', 0x0202: 'MLKEM1024' };
function parse(buf) {
  const recLen = buf.readUInt16BE(3), hs = buf.subarray(5, 5 + recLen);
  let p = 4 + 2 + 32; p += 1 + hs[p]; const cs = hs.readUInt16BE(p); p += 2 + cs; p += 1 + hs[p];
  const extEnd = p + 2 + hs.readUInt16BE(p); p += 2;
  const out = { record_bytes: 5 + recLen, handshake_bytes: recLen, cipher_suites: cs / 2, key_shares: [], supported_groups: [], extensions: 0 };
  while (p < extEnd) {
    const type = hs.readUInt16BE(p), len = hs.readUInt16BE(p + 2), body = hs.subarray(p + 4, p + 4 + len); out.extensions++;
    if (type === 51) { let q = 2; while (q < body.length) { const g = body.readUInt16BE(q), l = body.readUInt16BE(q + 2); out.key_shares.push({ group: GROUPS[g] || '0x' + g.toString(16), bytes: l }); q += 4 + l; } }
    if (type === 10) { for (let q = 2; q < body.length; q += 2) { const g = body.readUInt16BE(q); out.supported_groups.push(GROUPS[g] || '0x' + g.toString(16)); } }
    p += 4 + len;
  }
  return out;
}
function capture(opts) {
  return new Promise((resolve) => {
    const srv = net.createServer((s) => {
      let data = Buffer.alloc(0);
      s.on('data', (d) => { data = Buffer.concat([data, d]); if (data.length >= 5 && data.length >= 5 + data.readUInt16BE(3)) { s.destroy(); srv.close(); const r = parse(data); if (process.env.DUMP_HEX) r.hex = data.subarray(0, 5 + data.readUInt16BE(3)).toString('hex'); resolve(r); } });
    });
    srv.listen(0, '127.0.0.1', () => {
      const c = tls.connect({ host: '127.0.0.1', port: srv.address().port, servername: 'books.example.test', rejectUnauthorized: false, ...opts });
      c.on('error', () => {});
    });
  });
}
(async () => {
  const cases = { default: {}, x25519_only: { ecdhCurve: 'X25519' }, mlkem_hybrid_only: { ecdhCurve: 'X25519MLKEM768' }, classic_list: { ecdhCurve: 'X25519:P-256:P-384' } };
  const res = { node: process.version, openssl: process.versions.openssl };
  for (const [name, o] of Object.entries(cases)) { if (process.argv[2] && !process.argv.slice(2).includes(name)) continue;
    try { res[name] = await capture(o); } catch (e) { res[name] = { error: String(e) }; }
  }
  console.log(JSON.stringify(res, null, 1));
})();
