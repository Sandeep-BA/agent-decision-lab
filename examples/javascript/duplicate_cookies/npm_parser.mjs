// Which of two same-named cookies does the npm cookie package return? Author: Sandeep Belgavi.
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
const header = 'sid=first; lang=en; sid=second';
// The packages do not export package.json, so the versions are the ones pinned in package.json here.
for (const [name, version] of [['cookie', '2.0.2'], ['cookie-old', '0.7.2']]) {
  const lib = require(name);
  const parse = lib.parseCookie ?? lib.parse;
  console.log(`cookie ${version}: ${parse(header).sid}`);
}
