# forge_base64_bytes

**Author: Sandeep Belgavi**

Companion to the guide *A Misplaced = Changed What node-forge Read but Not the Hash* on aicassindra.com
(https://aicassindra.com/blogs/security/node_forge_1_4_6_base64_certificate.html).

`probe.cjs` decodes a synthetic record of 24 bytes from base64 text with a misplaced `=` and compares the values and three digests. Four recorded versions of node-forge are included. `strict.cjs` is a decoder that accepts only the normal spelling.

All data is synthetic. No secrets are needed; `.env.example` holds no credentials.

Files: probe.cjs, strict.cjs, test.cjs, package.json, measured_1.4.5.json, measured_1.4.6.json, measured_1.5.0.json, measured_1.6.0.json, .env.example.

## Prerequisites

Node.js 20 or newer (recorded with 22.17.0) and node-forge 1.6.0. For a comparison, a second folder with `npm install node-forge@1.4.5`.

## Run

```
node test.cjs
npm install
node probe.cjs .
```

## Expected output

The recorded files: 1.4.5 returns the value 256 for a zero byte while SHA-1, SHA-256 and SHA-512 stay the same; 1.4.6 returns bytes; 1.5.0 and 1.6.0 throw an error.

## Tests

`test.cjs` has six groups: the recorded versions, all 64 positions, two other decoders, and the strict decoder.

## Limitations

- Synthetic bytes. No certificate was changed and no chain was verified; for that effect see the advisory.
- The strict decoder expects standard base64 without line breaks; remove PEM lines first.
- Decoders of other libraries were not tested.
