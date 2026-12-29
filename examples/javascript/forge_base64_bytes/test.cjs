/* Checks of the recorded runs; node-forge is not needed. Author: Sandeep Belgavi. Run: node test.cjs */
'use strict';
const assert = require('assert');
const fs = require('fs');
const path = require('path');
const load = v => JSON.parse(fs.readFileSync(path.join(__dirname, 'measured_' + v + '.json'), 'utf8'));
const [a, b, c, d] = ['1.4.5', '1.4.6', '1.5.0', '1.6.0'].map(load);
const { decodeStrict } = require('./strict.cjs');
let n = 0;
const t = (name, fn) => { fn(); console.log('ok', ++n, name); };

t('1.4.5 returns a character above one byte and the digest stays equal', () => {
  const r = a.texts['position 0'];
  assert.deepStrictEqual(r['values above 255'], ['0: 256']);
  assert.strictEqual(r['flag at 0 reads as'], true);
  assert.deepStrictEqual(r['same digest as the record'], { sha1: true, sha256: true, sha512: true });
});
t('1.4.6 keeps bytes and still accepts the text', () => {
  const r = b.texts['position 0'];
  assert.deepStrictEqual([r['values above 255'], r['flag at 0 reads as'], r.length], [[], false, 24]);
});
t('1.5.0 and 1.6.0 reject the text', () => { for (const r of [c, d]) for (const k of Object.keys(r.texts)) if (k !== 'unchanged') assert.match(r.texts[k].error, /misplaced/); });
t('all 64 positions', () => {
  assert.deepStrictEqual([a, b, c, d].map(r => Object.values(r['one = at each of 64 positions'])), [[16, 0], [0, 0], [0, 48], [0, 48]]);
});
t('other decoders', () => {
  assert.strictEqual(a.texts['position 16']['Buffer.from'].length, 12);
  assert.strictEqual(a.texts['position 16'].atob.error, 'InvalidCharacterError');
});
t('strict decoder', () => {
  const good = a.texts.unchanged.text;
  assert.strictEqual(decodeStrict(good).length, 24);
  for (const k of Object.keys(a.texts)) if (k !== 'unchanged') assert.throws(() => decodeStrict(a.texts[k].text), k);
  for (const x of ['AA', 'AA=', 'AB==', 'AAC=', 'A A=', 'AA-_']) assert.throws(() => decodeStrict(x), x);
  assert.strictEqual(decodeStrict('AA==').length, 1);
});
console.log('all', n, 'passed');
