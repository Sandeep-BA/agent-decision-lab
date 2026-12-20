// What an odd-length hex string does to the process. Author: Sandeep Belgavi.
// usage: node odd_hex.mjs   (the risky write runs in a child process)
import { spawnSync } from 'node:child_process';

const child = `
  const http = require('node:http');
  const s = http.createServer((q, r) => { try { r.HOW('68656c6c6', 'hex'); r.end(); } catch (e) { console.log('threw', e.code); process.exit(0); } });
  s.listen(0, '127.0.0.1', () => fetch('http://127.0.0.1:' + s.address().port)
    .then(r => r.text()).then(t => { console.log('body', JSON.stringify(t)); process.exit(0); }, e => { console.log('client error'); process.exit(0); }));`;

console.log('node', process.version);
for (const how of ['write', 'end']) {
  const r = spawnSync(process.execPath, ['-e', child.replace('HOW', how)], { encoding: 'utf8', timeout: 60000 });
  const abort = /Assertion failed: [^\n]*/.exec(r.stderr)?.[0];
  console.log(how.padEnd(5), abort ? 'process aborted: ' + abort : r.stdout.trim() || `no result (status ${r.status}, ${r.error?.code ?? "no error"})`);
}
