// Author: Sandeep Belgavi. Probe how Chrome derives a download filename from Content-Disposition.
const { chromium } = require('playwright-core');
const CASES = [
  ['plain', 'attachment; filename="CASE-4107-return.pdf"'],
  ['unquoted_space', 'attachment; filename=CASE 4107 return.pdf'],
  ['rfc8187_utf8', `attachment; filename="return.pdf"; filename*=UTF-8''G%C3%A9etha%20return.pdf`],
  ['star_only', `attachment; filename*=UTF-8''%E0%B2%9C%E0%B3%86%E0%B2%A8%E0%B3%8D%E0%B2%AF.pdf`],
  ['raw_utf8_quoted', 'attachment; filename="Géetha return.pdf"'],
  ['path_slash', 'attachment; filename="../../etc/report.pdf"'],
  ['path_backslash', 'attachment; filename="..\\..\\Windows\\report.pdf"'],
  ['inner_quote_unescaped', 'attachment; filename="Jenya"s list.pdf"'],
  ['inner_quote_escaped', 'attachment; filename="Jenya\\"s list.pdf"'],
  ['semicolon_inside_quotes', 'attachment; filename="a;b.pdf"'],
  ['exe_extension', 'attachment; filename="invoice.pdf.exe"'],
  ['leading_dot', 'attachment; filename=".bashrc"'],
  ['reserved_windows', 'attachment; filename="CON.txt"'],
  ['trailing_dot_space', 'attachment; filename="report.pdf. "'],
  ['control_tab', 'attachment; filename="a\tb.pdf"'],
  ['percent_in_plain', 'attachment; filename="G%C3%A9etha.pdf"'],
  ['long_name', 'attachment; filename="' + 'x'.repeat(300) + '.pdf"'],
  ['inline', 'inline; filename="view.pdf"'],
];
(async () => {
  const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true });
  const ctx = await browser.newContext({ acceptDownloads: true });
  const page = await ctx.newPage();
  await page.route('https://bookstore.test/**', async (route) => {
    const u = new URL(route.request().url());
    if (u.pathname === '/') return route.fulfill({ status: 200, contentType: 'text/html', body: '<a id=a href="/d">d</a>' });
    const name = u.searchParams.get('c');
    const hdr = CASES.find(c => c[0] === name)[1];
    return route.fulfill({ status: 200, headers: { 'content-type': 'application/octet-stream', 'content-disposition': hdr }, body: 'synthetic' });
  });
  await page.goto('https://bookstore.test/');
  const out = [];
  for (const [name, hdr] of CASES) {
    try {
      const [dl] = await Promise.all([
        page.waitForEvent('download', { timeout: 8000 }),
        page.evaluate((n) => { const a = document.createElement('a'); a.href = '/d?c=' + n; document.body.appendChild(a); a.click(); }, name),
      ]);
      out.push({ name, header: hdr, suggested: dl.suggestedFilename() });
      await dl.cancel().catch(() => {});
    } catch (e) { out.push({ name, header: hdr, error: String(e.message).slice(0, 120) }); }
  }
  console.log(JSON.stringify({ chrome: browser.version(), results: out }, null, 1));
  await browser.close();
})();
