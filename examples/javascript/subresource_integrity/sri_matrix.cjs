// Load a third-party script under different integrity, crossorigin and CORS settings in Chrome,
// and record whether it ran. Author: Sandeep Belgavi. Two local HTTP servers on different ports
// play the shop and the CDN (two origins); every other request is aborted.
// Usage: PLAYWRIGHT_CORE=<path to playwright-core> CHROME=<path to chrome.exe> node sri_matrix.cjs
const crypto = require('node:crypto');
const http = require('node:http');

const LIB = "window.ranLib = (window.ranLib || 0) + 1;\n";
const LIB_CHANGED = "window.ranLib = (window.ranLib || 0) + 1; /* patch */\n";
const digest = (alg, body) => `${alg}-` + crypto.createHash(alg).update(body).digest('base64');

function cases() {
  const good384 = digest('sha384', LIB);
  const good256 = digest('sha256', LIB);
  const wrong256 = digest('sha256', 'something else');
  return [
    { name: 'no integrity, no crossorigin', attrs: '', serve: LIB, cors: false },
    { name: 'matching sha384, crossorigin, CORS header', attrs: `integrity="${good384}" crossorigin="anonymous"`, serve: LIB, cors: true },
    { name: 'matching sha384, crossorigin, no CORS header', attrs: `integrity="${good384}" crossorigin="anonymous"`, serve: LIB, cors: false },
    { name: 'matching sha384, no crossorigin attribute', attrs: `integrity="${good384}"`, serve: LIB, cors: true },
    { name: 'file changed on the CDN', attrs: `integrity="${good384}" crossorigin="anonymous"`, serve: LIB_CHANGED, cors: true },
    { name: 'two hashes, both match', attrs: `integrity="${good256} ${good384}" crossorigin="anonymous"`, serve: LIB, cors: true },
    { name: 'wrong sha256, matching sha384', attrs: `integrity="${wrong256} ${good384}" crossorigin="anonymous"`, serve: LIB, cors: true },
    { name: 'matching sha256, wrong sha384', attrs: `integrity="${good256} ${digest('sha384', 'x')}" crossorigin="anonymous"`, serve: LIB, cors: true },
    { name: 'unknown algorithm only', attrs: `integrity="md5-AAAA" crossorigin="anonymous"`, serve: LIB, cors: true },
  ];
}

function listen(handler) {
  return new Promise((resolve) => { const srv = http.createServer(handler); srv.listen(0, '127.0.0.1', () => resolve(srv)); });
}

async function run() {
  const { chromium } = require(process.env.PLAYWRIGHT_CORE || 'playwright-core');
  const all = cases();
  const cdn = await listen((req, res) => {
    const c = all[Number(new URL(req.url, 'http://x').searchParams.get('c'))];
    const headers = { 'Content-Type': 'text/javascript', 'Cache-Control': 'no-store' };
    if (c.cors) headers['Access-Control-Allow-Origin'] = '*';
    res.writeHead(200, headers); res.end(c.serve);
  });
  const CDN = 'http://127.0.0.1:' + cdn.address().port;
  const shop = await listen((req, res) => {
    const i = Number(new URL(req.url, 'http://x').searchParams.get('c'));
    res.writeHead(200, { 'Content-Type': 'text/html' });
    res.end(`<!doctype html><title>CASE-9550</title><script src="${CDN}/lib.js?c=${i}" ${all[i].attrs}></script>`);
  });
  const SHOP = 'http://127.0.0.1:' + shop.address().port;
  const browser = await chromium.launch({ executablePath: process.env.CHROME || 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true });
  const out = [];
  let version = '';
  try {
    version = browser.version();
    for (const [i, c] of all.entries()) {
      const context = await browser.newContext();
      await context.route('**/*', (route) => (route.request().url().startsWith('http://127.0.0.1:') ? route.continue() : route.abort()));
      const page = await context.newPage();
      const errors = [];
      page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text().slice(0, 90)); });
      await page.goto(`${SHOP}/order?c=${i}`);
      await page.waitForLoadState('load');
      const ran = await page.evaluate(() => window.ranLib || 0);
      out.push({ case: c.name, ran: ran === 1, console: errors[0] || '' });
      await context.close();
    }
  } finally {
    await browser.close(); shop.close(); cdn.close();
  }
  return { chrome: version, results: out };
}

if (require.main === module) run().then((r) => console.log(JSON.stringify(r, null, 1)));
module.exports = { run, cases, digest, LIB };
