// Which P-256 public keys does WebCrypto importKey accept, and what happens next?
// Author: Sandeep Belgavi. Runs unchanged on Node.js and Deno (globalThis.crypto.subtle).
// Synthetic points only. Also exports checkPoint, a curve check in plain BigInt arithmetic
// for code that must not depend on the runtime doing it.
// Usage: node run.mjs    or    deno run run.mjs
export const P = 0xffffffff00000001000000000000000000000000ffffffffffffffffffffffffn;
export const B = 0x5ac635d8aa3a93e7b3ebbd55769886bc651d06b0cc53b0f63bce3c3e27d2604bn;
export const Gx = 0x6b17d1f2e12c4247f8bce6e563a440f277037d812deb33a0f4a13945d898c296n;
export const Gy = 0x4fe342e2fe1a7f9b8ee7eb4a7c0f9e162bce33576b315ececbb6406837bf51f5n;

const mod = (a) => ((a % P) + P) % P;
function pow(b, e) { let r = 1n; b = mod(b); while (e > 0n) { if (e & 1n) r = r * b % P; b = b * b % P; e >>= 1n; } return r; }
const hex = (n) => n.toString(16).padStart(64, '0');
const bytes = (h) => Uint8Array.from(h.match(/../g).map((b) => parseInt(b, 16)));
const b64u = (u8) => btoa(String.fromCharCode(...u8)).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
export const raw = (x, y) => bytes('04' + hex(x) + hex(y));

// The smallest x of a real curve point, so that x + p still fits in 32 bytes: an unreduced coordinate.
export function smallPoint() {
  for (let x = 1n; ; x++) {
    const rhs = mod(x * x * x - 3n * x + B), y = pow(rhs, (P + 1n) / 4n);
    if (y * y % P === rhs) return [x, y];
  }
}

const toBigInt = (u8) => BigInt('0x' + Array.from(u8, (b) => b.toString(16).padStart(2, '0')).join(''));

// Uncompressed point check: 65 bytes, prefix 04, both coordinates below p, and on the curve.
export function checkPoint(u8) {
  if (!(u8 instanceof Uint8Array) || u8.length !== 65 || u8[0] !== 4) return 'not an uncompressed P-256 point';
  const x = toBigInt(u8.slice(1, 33)), y = toBigInt(u8.slice(33));
  if (x >= P || y >= P) return 'coordinate not reduced modulo p';
  if (mod(y * y) !== mod(x * x * x - 3n * x + B)) return 'not on the curve';
  return 'ok';
}

export function cases() {
  const [sx, sy] = smallPoint();
  return {
    'generator (valid)': raw(Gx, Gy),
    'y + 1 (off the curve)': raw(Gx, mod(Gy + 1n)),
    'x = 0, y = 0': raw(0n, 0n),
    'x = 1, y = 1': raw(1n, 1n),
    'x + p (unreduced copy of a valid point)': raw(sx + P, sy),
    'identity byte 00': new Uint8Array([0]),
    'compressed generator': bytes('03' + hex(Gx)),
  };
}

export async function probe() {
  const subtle = globalThis.crypto.subtle;
  const alg = { name: 'ECDH', namedCurve: 'P-256' };
  const mine = await subtle.generateKey(alg, false, ['deriveBits']);
  const out = [];
  for (const [name, data] of Object.entries(cases())) {
    const row = { case: name, checkPoint: data.length === 65 ? checkPoint(data) : 'n/a' };
    for (const fmt of ['raw', 'jwk']) {
      if (fmt === 'jwk' && data.length !== 65) { row[fmt] = 'n/a'; continue; }
      let key;
      try {
        key = fmt === 'raw'
          ? await subtle.importKey('raw', data, alg, true, [])
          : await subtle.importKey('jwk', { kty: 'EC', crv: 'P-256', x: b64u(data.slice(1, 33)), y: b64u(data.slice(33)) }, alg, true, []);
      } catch (e) { row[fmt] = 'rejected (' + (e.name || 'Error') + ')'; continue; }
      try {
        const bits = await subtle.deriveBits({ name: 'ECDH', public: key }, mine.privateKey, 256);
        row[fmt] = 'accepted, deriveBits ' + new Uint8Array(bits).length + ' bytes';
      } catch (e) { row[fmt] = 'accepted, deriveBits ' + (e.name || 'Error'); }
    }
    out.push(row);
  }
  const runtime = typeof Deno !== 'undefined' ? 'deno ' + Deno.version.deno : 'node ' + process.versions.node;
  return { runtime, results: out };
}
