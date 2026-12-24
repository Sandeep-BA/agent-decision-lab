// Measure req.ip in Express 5 for several 'trust proxy' settings. Author: Sandeep Belgavi.
// Run: npm install, then node probe_express.cjs > measured_express.json
// Express computes req.ip as proxyaddr(req, app.get('trust proxy fn')); this calls the same path on synthetic requests.
const express = require('express');
const CLIENT = '203.0.113.50', CDN = '198.51.100.7', LB = '10.0.0.5';
const scenarios = {
  'honest, two proxies': [`${CLIENT}, ${CDN}`, LB],
  'spoofed first entry, two proxies': [`192.0.2.66, ${CLIENT}, ${CDN}`, LB],
  'direct to app, spoofed header': ['192.0.2.66', CLIENT],
  'one proxy only (CDN bypassed to LB)': [`192.0.2.66, ${CLIENT}`, LB],
};
const settings = { 'false': false, '1': 1, '2': 2, 'true': true, 'loopback,10.0.0.5,198.51.100.7': 'loopback, 10.0.0.5, 198.51.100.7', '10.0.0.0/8': '10.0.0.0/8' };
const out = { express: require('express/package.json').version, rows: [] };
for (const [name, [hdr, peer]] of Object.entries(scenarios)) {
  const row = { scenario: name };
  for (const [label, value] of Object.entries(settings)) {
    const app = express();
    app.set('trust proxy', value);
    const req = Object.create(app.request);
    req.app = app;
    req.headers = { 'x-forwarded-for': hdr };
    req.socket = req.connection = { remoteAddress: peer };
    row[`trust proxy=${label}`] = req.ip;
  }
  out.rows.push(row);
}
console.log(JSON.stringify(out, null, 1));
