// Author: Sandeep Belgavi. Find where Node's JSON.parse fails on deep nesting.
console.log(process.version);
for (const d of [1000, 5000, 10000, 100000, 1000000, 5000000]) {
  const s = '['.repeat(d) + ']'.repeat(d);
  const t = process.hrtime.bigint();
  let r; try { JSON.parse(s); r = 'ok'; } catch (e) { r = e.constructor.name + ': ' + e.message.slice(0, 60); }
  console.log('array', d, r, Number(process.hrtime.bigint() - t) / 1e6, 'ms');
}
let v = []; for (let i = 0; i < 100000; i++) v = [v];
try { JSON.stringify(v); console.log('stringify 100000 ok'); } catch (e) { console.log('stringify 100000', e.constructor.name); }
