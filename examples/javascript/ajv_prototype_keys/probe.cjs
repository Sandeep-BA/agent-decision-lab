// Keys named like Object.prototype members in ajv validation. Author: Sandeep Belgavi.
// Usage: node probe.cjs <directory that contains node_modules/ajv>
'use strict';
const path = require('node:path');
const { createRequire } = require('node:module');
const req = createRequire(path.resolve(process.argv[2] || '.', 'package.json'));
const Ajv2020 = req('ajv/dist/2020').default;
const version = d => req(`${d}/package.json`).version;

// Tool arguments built from a shared part and a tool part: the usual reason for unevaluatedProperties.
const base = { type: 'object', properties: { case: { type: 'string' } }, required: ['case'] };
const schemas = {
  'additionalProperties, flat': { ...base, additionalProperties: false },
  'unevaluatedProperties, flat': { ...base, unevaluatedProperties: false },
  'unevaluatedProperties, allOf': { allOf: [base, { properties: { reason: { type: 'string' } } }], unevaluatedProperties: false },
  'unevaluatedProperties, oneOf': { ...base, oneOf: [{ properties: { refund: { type: 'integer' } }, required: ['refund'] }, { properties: { replacement: { type: 'string' } }, required: ['replacement'] }], unevaluatedProperties: false },
  'unevaluatedProperties, patternProperties': { ...base, patternProperties: { '^x-': true }, unevaluatedProperties: false },
};
const extras = ['approved', 'toString', 'constructor', 'hasOwnProperty', 'valueOf', '__proto__'];

function check(fn) { try { return fn() ? 'accepted' : 'rejected'; } catch (e) { return `${e.name}: ${e.message}`; } }

const out = { ajv: version('ajv'), 'fast-deep-equal': version('fast-deep-equal'), node: process.version, extra: {}, unique: {} };
for (const [name, schema] of Object.entries(schemas)) {
  const validate = new Ajv2020({ strict: false }).compile(schema);
  const refund = name.endsWith('oneOf') ? { refund: 1 } : {};
  // JSON.parse creates an own property also for "__proto__", as a request body would.
  const body = key => JSON.parse(JSON.stringify({ case: 'CASE-1', ...refund }).slice(0, -1) + `,${JSON.stringify(key)}:"x"}`);
  out.extra[name] = Object.fromEntries(extras.map(k => [k, check(() => validate(body(k)))]));
}
const strings = new Ajv2020({ strict: false }).compile({ type: 'array', items: { type: 'string' }, uniqueItems: true });
const any = new Ajv2020({ strict: false }).compile({ type: 'array', uniqueItems: true });
out.unique['["a","a"]'] = check(() => strings(['a', 'a']));
out.unique['["__proto__","__proto__"]'] = check(() => strings(['__proto__', '__proto__']));
out.unique['["toString"]'] = check(() => strings(['toString']));
out.unique['two equal objects with a toString key'] = check(() => any(JSON.parse('[{"toString":"x"},{"toString":"x"}]')));
// The same oneOf schema as standalone code, which projects generate at build time and commit.
const standalone = req('ajv/dist/standalone').default;
const source = new Ajv2020({ strict: false, code: { source: true } });
const mod = { exports: {} };
new Function('module', 'exports', 'require', standalone(source, source.compile(schemas['unevaluatedProperties, oneOf'])))(mod, mod.exports, req);
const generated = mod.exports.default || mod.exports;
out.standalone = Object.fromEntries(extras.map(k => [k, check(() => generated(JSON.parse(`{"case":"CASE-1","refund":1,${JSON.stringify(k)}:"x"}`)))]));
const args = JSON.parse('{"case":"CASE-1","toString":"x"}');
out.after = { 'template string': check(() => `${args}`), 'JSON.stringify': JSON.stringify(args) };
console.log(JSON.stringify(out, null, 1));
