// Replay the scenarios in a real Chrome and compare the Cookie header with the model. Author: Sandeep Belgavi.
// Chrome resolves *.localhost to the loopback address and treats it as trustworthy, so no certificate is needed.
import http from 'node:http';
import { createRequire } from 'node:module';
import { SCENARIOS, VISITS, model } from './cookies.mjs';

const require = createRequire(import.meta.url);
const { chromium } = require(process.env.PLAYWRIGHT_CORE || 'playwright-core');

let line = null, seen = '';
const server = http.createServer((req, res) => {
  if (req.url !== '/favicon.ico') seen = req.headers.cookie ?? '';
  if (line) res.setHeader('Set-Cookie', line);
  res.setHeader('Content-Type', 'text/html');
  res.end('<!doctype html><link rel="icon" href="data:,"><title>ok</title>');
});
await new Promise(r => server.listen(0, 'localhost', r));
const { port } = server.address();
const browser = await chromium.launch(process.env.CHROME ? { executablePath: process.env.CHROME } : { channel: 'chrome' });
let wrong = 0;
try {
  console.log('Chrome', browser.version());
  for (const [name, { steps }] of Object.entries(SCENARIOS)) {
    const context = await browser.newContext();
    const page = await context.newPage();
    for (const [host, path, set] of steps) {
      line = set;
      await page.goto(`http://${host}:${port}${path}`);
    }
    line = null;
    const want = model(name).headers;
    for (const [i, [host, path]] of VISITS.entries()) {
      await page.goto(`http://${host}:${port}${path}`);
      const same = seen === want[i];
      wrong += !same;
      console.log(`${same ? 'same as model' : 'DIFFERENT, model ' + want[i]} | ${name} | ${path} | ${seen}`);
    }
    await context.close();
  }
} finally {
  await browser.close();
  server.close();
}
process.exitCode = wrong ? 1 : 0;
