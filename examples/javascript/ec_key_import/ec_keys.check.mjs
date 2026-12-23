// Tests for ec_keys.mjs. Author: Sandeep Belgavi. Run: node --test ec_keys.check.mjs
import test from 'node:test';
import assert from 'node:assert';
import { readFileSync } from 'node:fs';
import { P, Gx, Gy, cases, checkPoint, probe, raw, smallPoint } from './ec_keys.mjs';

const recorded = (f) => JSON.parse(readFileSync(new URL(f, import.meta.url), 'utf8'));

test('checkPoint accepts the generator and refuses every invalid point', () => {
  const c = cases();
  assert.strictEqual(checkPoint(c['generator (valid)']), 'ok');
  for (const k of ['y + 1 (off the curve)', 'x = 0, y = 0', 'x = 1, y = 1']) assert.strictEqual(checkPoint(c[k]), 'not on the curve', k);
  assert.strictEqual(checkPoint(c['x + p (unreduced copy of a valid point)']), 'coordinate not reduced modulo p');
  assert.strictEqual(checkPoint(c['identity byte 00']), 'not an uncompressed P-256 point');
});

test('the unreduced case is a real point written with x + p', () => {
  const [x, y] = smallPoint();
  assert.strictEqual(checkPoint(raw(x, y)), 'ok');
  assert.ok(x + P < 2n ** 256n);
  assert.strictEqual(checkPoint(raw(Gx, Gy)), 'ok');
});

test('this runtime agrees with the recorded run of the same runtime family', async () => {
  const r = await probe();
  if (!r.runtime.startsWith('node ')) return;
  assert.deepStrictEqual(r.results, recorded('./expected_output_node22.json').results);
});

test('Deno 2.9.9 accepted off-curve points and 2.9.10 rejects them (recorded runs)', () => {
  const old = recorded('./expected_output_deno2.9.9.json').results, now = recorded('./expected_output_deno2.9.10.json').results;
  for (let i = 1; i <= 4; i++) {
    assert.match(old[i].raw, /^accepted, deriveBits TypeError$/, old[i].case);
    assert.strictEqual(now[i].raw, 'rejected (DataError)', now[i].case);
  }
  assert.strictEqual(old[6].raw, 'accepted, deriveBits 32 bytes');
  assert.strictEqual(now[6].raw, 'accepted, deriveBits 32 bytes');
});
