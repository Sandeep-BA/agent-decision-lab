// JavaScript side of the plus sign probe. Author: Sandeep Belgavi.
import qs from 'node:querystring';
for (const v of ['C++ basics', '2026-12-28T10:00:00+05:30', '50% off']) {
  console.log(['encodeURIComponent', v, encodeURIComponent(v)].join('\t'));
  console.log(['encodeURI', v, encodeURI(v)].join('\t'));
  console.log(['URLSearchParams', v, new URLSearchParams({ q: v }).toString().slice(2)].join('\t'));
  const u = new URL('http://localhost/'); u.search = '?q=' + v;
  console.log(['url.search = ...', v, u.search.slice(3)].join('\t'));
}
for (const q of ['a+b', 'a%20b', 'a%2Bb']) {
  console.log(['decodeURIComponent', q, decodeURIComponent(q)].join('\t'));
  console.log(['URLSearchParams.get', q, new URLSearchParams('q=' + q).get('q')].join('\t'));
  console.log(['querystring.parse', q, qs.parse('q=' + q).q].join('\t'));
}
