// The integrity check of the Subresource Integrity specification, written out so it can run
// in a build step before a page is published. Author: Sandeep Belgavi.
// Usage: node sri.cjs <file> [integrity]   prints the sha384 value, or checks a given one.
const crypto = require('node:crypto');
const fs = require('node:fs');

const STRENGTH = { sha256: 1, sha384: 2, sha512: 3 };

function integrityFor(body, alg = 'sha384') {
  return `${alg}-` + crypto.createHash(alg).update(body).digest('base64');
}

// Parse the attribute: unknown algorithms are ignored. Only the strongest algorithm present
// counts, and any one of its values may match. No usable value means no check at all.
function check(attr, body) {
  const items = attr.trim().split(/\s+/).filter(Boolean)
    .map((t) => { const m = /^(sha256|sha384|sha512)-([A-Za-z0-9+/=_-]+)(\?.*)?$/.exec(t); return m && { alg: m[1], value: m[2] }; })
    .filter(Boolean);
  if (!items.length) return { verdict: 'no usable hash, loads unchecked' };
  const top = Math.max(...items.map((i) => STRENGTH[i.alg]));
  const strongest = items.filter((i) => STRENGTH[i.alg] === top);
  const ok = strongest.some((i) => `${i.alg}-${i.value}` === integrityFor(body, i.alg));
  return { verdict: ok ? 'match' : 'blocked', algorithm: strongest[0].alg };
}

if (require.main === module) {
  const [file, attr] = process.argv.slice(2);
  if (!file) { console.error('usage: node sri.cjs <file> [integrity]'); process.exit(2); }
  const body = fs.readFileSync(file);
  if (!attr) console.log(integrityFor(body));
  else { const r = check(attr, body); console.log(JSON.stringify(r)); process.exit(r.verdict === 'blocked' ? 1 : 0); }
}
module.exports = { check, integrityFor };
