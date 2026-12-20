// Author: Sandeep Belgavi. Run with: node --test growth.check.mjs   (the last test needs npm install)
import test from 'node:test';
import assert from 'node:assert/strict';
import { counts } from './growth.mjs';

const KB = 1024, MB = 1024 * KB;

test('concat copies about half of chunks times size', () => {
  const c = counts('concat', 8 * MB, 64 * KB);
  // sum of k * chunk for k = 2..128
  assert.equal(c.copied, (128 * 129 / 2 - 1) * 64 * KB);
  assert.equal(c.scanned, (128 * 129 / 2) * 64 * KB);
});

test('doubling copies each byte at most three times, for any chunk size', () => {
  for (const chunk of [1, 7, 100, 4096, 64 * KB, MB]) for (const size of [1, 999, 4097, 300000])
    assert.ok(counts('grow', size, chunk).copied <= 3 * size, `${size} ${chunk}`);
});

test('twice the size: concat does four times the work, doubling twice', () => {
  const ratio = s => counts(s, 8 * MB, 64 * KB).copied / counts(s, 4 * MB, 64 * KB).copied;
  assert.ok(Math.abs(ratio('concat') - 4) < 0.05);
  assert.ok(Math.abs(ratio('grow') - 2) < 0.05);
});

test('a message in one chunk costs nothing extra with concat', () => {
  assert.equal(counts('concat', 5000, 64 * KB).copied, 0);
});

test('the model predicts the buffers the installed SDK allocates', async t => {
  let measure;
  try { measure = await import('./measure.mjs'); } catch { return t.skip('run npm install first'); }
  const { createRequire } = await import('node:module');
  const version = createRequire(import.meta.url)('./node_modules/@modelcontextprotocol/server/package.json').version;
  const strategy = version === '2.5.0' ? 'concat' : 'grow';
  for (const size of [MB, 3 * MB + 17]) assert.equal(await measure.allocated(size), counts(strategy, size, 64 * KB).allocated);
});
