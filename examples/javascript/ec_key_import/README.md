# ec_key_import

**Author: Sandeep Belgavi**

Companion to the guide *Deno 2.9.10 Rejects Off-Curve EC Public Keys at Import* on aicassindra.com
(https://aicassindra.com/blogs/security/deno_2_9_10_ec_public_key_validation.html).

`ec_keys.mjs` imports seven synthetic P-256 public keys with WebCrypto (`raw` and `jwk`) and tries ECDH `deriveBits` with each: the generator, points off the curve, an unreduced coordinate, the identity byte and a compressed point. `checkPoint` checks an uncompressed point in BigInt arithmetic, for code that must not rely on the runtime. `ecdsa_formats.mjs` repeats the off-curve case for P-256 and P-384 in `raw`, `jwk` and `spki` with ECDSA verify and export.

Files: ec_keys.mjs, run.mjs, ecdsa_formats.mjs, ec_keys.check.mjs, expected_output_*.json, expected_ecdsa_*.json, .env.example.

## Prerequisites

Node.js 18 or newer, no packages; recorded with Node.js 22.17.0 on Windows 11. The Deno runs used the official release binaries of Deno 2.9.9 and 2.9.10 (sha256 checked against the release files).

## Run

```
node run.mjs
deno run run.mjs
node ecdsa_formats.mjs
deno run ecdsa_formats.mjs
node --test ec_keys.check.mjs
```

## Expected output

```
{
 "runtime": "deno 2.9.9",
 "results": [
  {
   "case": "generator (valid)",
   "checkPoint": "ok",
   "raw": "accepted, deriveBits 32 bytes",
   "jwk": "accepted, deriveBits 32 bytes"
  },
  {
   "case": "y + 1 (off the curve)",
   "checkPoint": "not on the curve",
   "raw": "accepted, deriveBits TypeError",
   "jwk": "accepted, deriveBits TypeError"
  },
  {
   "case": "x = 0, y = 0",
   "checkPoint": "not on the curve",
   "raw": "accepted, deriveBits TypeError",
   "jwk": "accepted, deriveBits TypeError"
  },
  {
   "case": "x = 1, y = 1",
   "checkPoint": "not on the curve",
   "raw": "accepted, deriveBits TypeError",
   "jwk": "accepted, deriveBits TypeError"
  },
  {
   "case": "x + p (unreduced copy of a valid point)",
   "checkPoint": "coordinate not reduced modulo p",
   "raw": "accepted, deriveBits TypeError",
   "jwk": "accepted, deriveBits TypeError"
  },
  {
   "case": "identity byte 00",
   "checkPoint": "n/a",
   "raw": "rejected (DataError)",
   "jwk": "n/a"
  },
  {
   "case": "compressed generator",
   "checkPoint": "n/a",
   "raw": "accepted, deriveBits 32 bytes",
   "jwk": "n/a"
  }
 ]
}
```

## Tests

Four tests: `checkPoint` on every case, the unreduced case being a real point, the running Node.js matching its recorded run, and the recorded Deno runs (off-curve points accepted by 2.9.9 and rejected with DataError by 2.9.10).

## Limitations

- P-256 and P-384 public keys only; private key import and other curves were not probed.
- This shows what each runtime accepts. It is not a demonstration of an attack: on 2.9.9 the later operations failed with errors.
