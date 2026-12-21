// Author: Sandeep Belgavi. Original teaching example for aicassindra.com.
//
// 64-bit identifiers in JSON, read by JavaScript. JSON.parse turns every number into an IEEE 754 double,
// so integers above 2^53 - 1 are rounded to the nearest double: a different id that still looks valid.
// This module shows the rounding, finds which ids collide, and compares three repairs:
//   1. send ids as strings,
//   2. read the original digits with the reviver's source text (context.source, Node.js 21+ / V8 11.4+),
//   3. detect unsafe integers after parsing and refuse the document.
// Standard library only; no network.

export const MAX_SAFE = Number.MAX_SAFE_INTEGER; // 9007199254740991 = 2^53 - 1

// Five synthetic order ids for Belgavi's Book Store, as a server with 64-bit ids would send them.
export const BODY = '{"orders":[' +
  '{"id":9007199254740991,"title":"Ledger of Small Things"},' +
  '{"id":9007199254740993,"title":"The Quiet Index"},' +
  '{"id":1328467534893056001,"title":"Maps for Jenya"},' +
  '{"id":1328467534893056002,"title":"Tanishka and the Tide"},' +
  '{"id":42,"title":"Short Id"}]}';

export const SENT = ['9007199254740991', '9007199254740993', '1328467534893056001', '1328467534893056002', '42'];

// Naive parse: what most clients do.
export function naive(body = BODY) {
  return JSON.parse(body).orders.map((o) => String(o.id));
}

// Repair 2: keep the digits of every integer that is not safe, as a BigInt.
export function withSource(body = BODY) {
  const parsed = JSON.parse(body, function (key, value, context) {
    if (typeof value === 'number' && !Number.isSafeInteger(value) && context && /^-?\d+$/.test(context.source)) {
      return BigInt(context.source);
    }
    return value;
  });
  return parsed.orders.map((o) => String(o.id));
}

export function sourceTextSupported() {
  let seen = false;
  JSON.parse('1', (k, v, context) => { seen = context !== undefined && context.source === '1'; return v; });
  return seen;
}

// Repair 3: refuse any document that carries an integer that cannot be represented exactly.
export function strict(body = BODY) {
  const bad = [];
  JSON.parse(body, (key, value) => {
    if (typeof value === 'number' && Number.isInteger(value) && !Number.isSafeInteger(value)) bad.push(key);
    return value;
  });
  if (bad.length) throw new RangeError(`unsafe integer in field(s): ${[...new Set(bad)].join(', ')}`);
  return JSON.parse(body).orders.map((o) => String(o.id));
}

// The distance from n to the next double: 2 ** (floor(log2(n)) - 52) for n >= 2 ** 53.
export function spacing(n) {
  const big = BigInt(n);
  if (big < 2n ** 53n) return 1n;
  return 2n ** BigInt(big.toString(2).length - 1 - 52);
}

// How many distinct integers in [start, start + count) map to the same double as another one.
export function collisions(start, count) {
  const seen = new Map();
  for (let i = 0n; i < BigInt(count); i++) {
    const d = Number(BigInt(start) + i);
    seen.set(d, (seen.get(d) || 0) + 1);
  }
  let lost = 0;
  for (const c of seen.values()) lost += c - 1;
  return { distinctDoubles: seen.size, lost };
}

if (import.meta.url === `file://${process.argv[1].replaceAll('\\', '/')}` || process.argv[1]?.endsWith('ids.mjs')) {
  console.log(`node ${process.version}, reviver source text: ${sourceTextSupported() ? 'yes' : 'no'}`);
  const n = naive();
  const s = sourceTextSupported() ? withSource() : SENT.map(() => 'n/a');
  console.log('sent                  naive JSON.parse      reviver with source');
  SENT.forEach((v, i) => console.log(`${v.padEnd(21)} ${n[i].padEnd(21)} ${s[i]}${n[i] === v ? '' : '   <- changed'}`));
  try { strict(); } catch (e) { console.log('strict parse: ' + e.message); }
  for (const p of [53, 60, 63]) {
    const start = 2n ** BigInt(p);
    const c = collisions(start, 1000);
    console.log(`1000 consecutive ids from 2^${p}: ${c.distinctDoubles} distinct doubles, ${c.lost} ids lost, spacing ${spacing(start)}`);
  }
}
