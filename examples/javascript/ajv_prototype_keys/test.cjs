// Tests read the recorded runs; no package is needed. Author: Sandeep Belgavi.   node test.cjs
'use strict';
const assert = require('node:assert/strict');
const load = v => require(`./measured_${v}.json`);
const old = load('8.20.0'), older = load('8.20.0_fde_3.1.3'), now = load('8.21.0');
const names = ['toString', 'constructor', 'hasOwnProperty', 'valueOf', '__proto__'];
for (const s of ['unevaluatedProperties, oneOf', 'unevaluatedProperties, patternProperties']) {
  for (const k of names) { assert.equal(old.extra[s][k], 'accepted'); assert.equal(now.extra[s][k], 'rejected'); }
  assert.equal(old.extra[s].approved, 'rejected');
}
for (const s of ['additionalProperties, flat', 'unevaluatedProperties, flat', 'unevaluatedProperties, allOf'])
  for (const k of names) assert.equal(old.extra[s][k], 'rejected');
for (const k of names) { assert.equal(old.standalone[k], 'accepted'); assert.equal(now.standalone[k], 'rejected'); }
assert.equal(old.unique['["__proto__","__proto__"]'], 'accepted');
assert.equal(now.unique['["__proto__","__proto__"]'], 'rejected');
assert.match(older.unique['two equal objects with a toString key'], /^TypeError/);
assert.match(old.after['template string'], /^TypeError/);
console.log('ok: 5 groups of recorded results');
