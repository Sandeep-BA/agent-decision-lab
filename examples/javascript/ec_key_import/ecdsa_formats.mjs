// Off-curve EC public keys across formats (raw, JWK, SPKI), curves and ECDSA operations.
// Author: Sandeep Belgavi. Runs on Deno and Node. Synthetic keys only. Usage: node ecdsa_formats.mjs
const subtle = globalThis.crypto.subtle;
const b64u = (u8) => btoa(String.fromCharCode(...u8)).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
const SPKI_P256 = '3059301306072a8648ce3d020106082a8648ce3d030107034200';
const SPKI_P384 = '3076301006072a8648ce3d020106052b81040022036200';
const hexb = (h) => Uint8Array.from(h.match(/../g).map((b) => parseInt(b, 16)));
const cat = (a, b) => { const o = new Uint8Array(a.length + b.length); o.set(a); o.set(b, a.length); return o; };
async function tryOp(f) { try { const r = await f(); return r === undefined ? 'ok' : r; } catch (e) { return (e.name || 'Error'); } }
const out = [];
for (const [curve, spki, size] of [['P-256', SPKI_P256, 32], ['P-384', SPKI_P384, 48]]) {
  const ecdsa = await subtle.generateKey({ name: 'ECDSA', namedCurve: curve }, true, ['sign', 'verify']);
  const good = new Uint8Array(await subtle.exportKey('raw', ecdsa.publicKey));
  const bad = good.slice(); bad[bad.length - 1] ^= 1; // flip one bit of y: off the curve
  const sig = await subtle.sign({ name: 'ECDSA', hash: 'SHA-256' }, ecdsa.privateKey, new TextEncoder().encode('CASE-9512'));
  for (const [label, pt] of [['valid', good], ['y bit flipped', bad]]) {
    const row = { curve, key: label };
    const forms = {
      raw: () => subtle.importKey('raw', pt, { name: 'ECDSA', namedCurve: curve }, true, ['verify']),
      jwk: () => subtle.importKey('jwk', { kty: 'EC', crv: curve, x: b64u(pt.slice(1, 1 + size)), y: b64u(pt.slice(1 + size)) }, { name: 'ECDSA', namedCurve: curve }, true, ['verify']),
      spki: () => subtle.importKey('spki', cat(hexb(spki), pt), { name: 'ECDSA', namedCurve: curve }, true, ['verify']),
    };
    for (const [fmt, imp] of Object.entries(forms)) {
      let key;
      try { key = await imp(); } catch (e) { row[fmt] = 'import ' + (e.name || 'Error'); continue; }
      const v = await tryOp(() => subtle.verify({ name: 'ECDSA', hash: 'SHA-256' }, key, sig, new TextEncoder().encode('CASE-9512')));
      const ex = await tryOp(async () => (new Uint8Array(await subtle.exportKey('raw', key))).length + ' bytes');
      row[fmt] = 'import ok; verify ' + v + '; export ' + ex;
    }
    out.push(row);
  }
}
const rt = typeof Deno !== 'undefined' ? 'deno ' + Deno.version.deno : 'node ' + process.versions.node;
console.log(JSON.stringify({ runtime: rt, results: out }, null, 1));
