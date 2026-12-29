/* What node-forge returns for base64 text with a misplaced "=". Author: Sandeep Belgavi.
   Usage: node probe.cjs FOLDER   (a folder in which node-forge is installed). Synthetic bytes; no certificate is used. */
'use strict';
const path = require('path');
const crypto = require('crypto');
const { createRequire } = require('module');
const req = createRequire(path.resolve(process.argv[2] || '.', 'x.js'));
const forge = req('node-forge');
const codes = s => [...s].map(c => c.charCodeAt(0));
const forgeHash = (name, s) => { const d = forge.md[name].create(); d.update(s); return d.digest().toHex(); };

// A synthetic record: 24 bytes, two flags are the bytes at positions 0 and 12.
const record = Buffer.from([0, 7, 1, 9, 65, 66, 67, 68, 10, 11, 12, 13, 0, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30]);
const good = record.toString('base64');
const put = (text, at) => text.slice(0, at) + '=' + text.slice(at + 1);
const texts = { unchanged: good, 'position 0': put(good, 0), 'position 16': put(good, 16), 'position 1': put(good, 1), 'position 2': put(good, 2), 'position 4': put(good, 4) };

const out = { 'node-forge': req('node-forge/package.json').version, record: codes(record.toString('latin1')).join(' '), texts: {} };
for (const [name, text] of Object.entries(texts)) {
  let r;
  try {
    const s = forge.util.decode64(text), c = codes(s);
    r = { text, length: c.length, 'values above 255': c.map((v, i) => [i, v]).filter(([, v]) => v > 255).map(([i, v]) => i + ': ' + v),
      'flag at 0 reads as': s.charCodeAt(0) !== 0, 'flag at 12 reads as': s.charCodeAt(12) !== 0,
      'same digest as the record': Object.fromEntries(['sha1', 'sha256', 'sha512'].map(h => [h, forgeHash(h, s) === crypto.createHash(h).update(record).digest('hex')])) };
  } catch (e) { r = { text, error: e.message }; }
  const b = Buffer.from(text, 'base64');
  r['Buffer.from'] = { length: b.length, 'equal to the record': b.equals(record) };
  try { r.atob = { length: atob(text).length }; } catch (e) { r.atob = { error: e.name }; }
  out.texts[name] = r;
}
// Every position in every group, for one long text of zero bytes: how often is a value above 255 returned?
const zeros = Buffer.alloc(48).toString('base64');
let above = 0, thrown = 0;
for (let i = 0; i < zeros.length; i++) { try { if (codes(forge.util.decode64(put(zeros, i))).some(v => v > 255)) above++; } catch { thrown++; } }
out['one = at each of 64 positions'] = { 'value above 255': above, 'error thrown': thrown };
console.log(JSON.stringify(out, null, 1));
