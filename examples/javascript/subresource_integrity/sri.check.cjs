// Tests for sri.cjs, and for agreement with the Chrome run recorded in expected_output.json.
// Author: Sandeep Belgavi. Run: node --test sri.check.cjs
// Set PLAYWRIGHT_CORE (and CHROME if needed) to also re-run the matrix in Chrome.
const test = require('node:test');
const assert = require('node:assert');
const { check, integrityFor } = require('./sri.cjs');
const { cases, LIB } = require('./sri_matrix.cjs');
const recorded = require('./expected_output.json');

test('the hash of the library is the sha384 value the page pins', () => {
  assert.strictEqual(integrityFor(LIB), cases()[1].attrs.match(/integrity="([^"]+)"/)[1]);
});

test('only the strongest algorithm counts', () => {
  const good256 = integrityFor(LIB, 'sha256'), good384 = integrityFor(LIB, 'sha384');
  assert.strictEqual(check(`${integrityFor('x', 'sha256')} ${good384}`, LIB).verdict, 'match');
  assert.strictEqual(check(`${good256} ${integrityFor('x', 'sha384')}`, LIB).verdict, 'blocked');
  assert.strictEqual(check(`${good256} ${good384}`, LIB).algorithm, 'sha384');
});

test('an attribute with no known algorithm checks nothing', () => {
  assert.strictEqual(check('md5-AAAA', LIB).verdict, 'no usable hash, loads unchecked');
  assert.strictEqual(check('', LIB).verdict, 'no usable hash, loads unchecked');
});

test('the hash part of the model agrees with Chrome on every recorded case with CORS in order', () => {
  for (const [i, c] of cases().entries()) {
    const m = c.attrs.match(/integrity="([^"]+)"/);
    const corsOk = !m || (c.cors && c.attrs.includes('crossorigin'));
    if (!corsOk) { assert.strictEqual(recorded.results[i].ran, false, c.name); continue; }
    const expected = m ? check(m[1], c.serve).verdict !== 'blocked' : true;
    assert.strictEqual(recorded.results[i].ran, expected, c.name);
  }
});

test('Chrome still gives the recorded results', { skip: !process.env.PLAYWRIGHT_CORE && 'set PLAYWRIGHT_CORE to run Chrome' }, async () => {
  const { run } = require('./sri_matrix.cjs');
  const r = await run();
  assert.deepStrictEqual(r.results.map((x) => [x.case, x.ran]), recorded.results.map((x) => [x.case, x.ran]));
});
