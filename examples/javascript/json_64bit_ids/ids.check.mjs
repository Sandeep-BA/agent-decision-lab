// Author: Sandeep Belgavi. Expected outcomes for ids.mjs. Run: node --test ids.check.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import { BODY, SENT, naive, withSource, strict, spacing, collisions, sourceTextSupported } from './ids.mjs';

test('naive parse changes three of five ids', () => {
  const got = naive();
  assert.deepEqual(got, ['9007199254740991', '9007199254740992', '1328467534893056000', '1328467534893056000', '42']);
  assert.equal(got.filter((v, i) => v !== SENT[i]).length, 3);
});

test('two different orders collapse into one key', () => {
  const byId = new Map(JSON.parse(BODY).orders.map((o) => [o.id, o.title]));
  assert.equal(byId.size, 4);
  assert.equal(byId.get(1328467534893056000), 'Tanishka and the Tide');
});

test('reviver source text keeps every id', { skip: !sourceTextSupported() }, () => {
  assert.deepEqual(withSource(), SENT);
});

test('ids sent as strings survive', () => {
  const body = BODY.replace(/"id":(\d+)/g, '"id":"$1"');
  assert.deepEqual(JSON.parse(body).orders.map((o) => o.id), SENT);
});

test('strict parse refuses the document', () => {
  assert.throws(() => strict(), /unsafe integer in field\(s\): id/);
  assert.deepEqual(strict('{"orders":[{"id":42}]}'), ['42']);
});

test('spacing doubles with each power of two', () => {
  assert.equal(spacing(2n ** 53n - 1n), 1n);
  assert.equal(spacing(2n ** 53n), 2n);
  assert.equal(spacing(2n ** 60n), 256n);
  assert.equal(spacing(2n ** 63n), 2048n);
  assert.equal(Number(2n ** 63n + 1023n), Number(2n ** 63n));
  assert.notEqual(Number(2n ** 63n + 1025n), Number(2n ** 63n));
});

test('collisions in 1000 consecutive ids', () => {
  assert.deepEqual(collisions(2n ** 53n - 1000n, 1000), { distinctDoubles: 1000, lost: 0 });
  assert.deepEqual(collisions(2n ** 53n, 1000), { distinctDoubles: 501, lost: 499 });
  assert.deepEqual(collisions(2n ** 63n, 1000), { distinctDoubles: 1, lost: 999 });
});
