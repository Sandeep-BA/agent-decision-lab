// Same cookie name, several stored cookies: what is sent, and what a server reads. Author: Sandeep Belgavi.
// A small model of the RFC 6265 rules for storing, matching and ordering cookies, plus a duplicate detector.
import { pathToFileURL } from 'node:url';

const domainMatch = (host, domain) => host === domain || host.endsWith('.' + domain);
const pathMatch = (path, cookiePath) =>
  path === cookiePath || (path.startsWith(cookiePath) && (cookiePath.endsWith('/') || path[cookiePath.length] === '/'));
const defaultPath = path => path.lastIndexOf('/') > 0 ? path.slice(0, path.lastIndexOf('/')) : '/';

export class Jar {
  cookies = [];
  clock = 0;

  // Store one Set-Cookie line that `host` sent for `path`. Returns what happened to it.
  set(host, path, line) {
    const [pair, ...attrs] = line.split(';').map(s => s.trim());
    const at = pair.indexOf('=');
    const a = Object.fromEntries(attrs.map(s => { const [k, v = ''] = s.split('='); return [k.toLowerCase(), v]; }));
    const c = { name: pair.slice(0, at), value: pair.slice(at + 1), host: a.domain ? a.domain.replace(/^\./, '') : host,
      hostOnly: !a.domain, path: a.path?.startsWith('/') ? a.path : defaultPath(path) };
    if (!c.hostOnly && !domainMatch(host, c.host)) return 'rejected';
    if (c.name.startsWith('__Host-') && !('secure' in a && c.hostOnly && a.path === '/')) return 'rejected';
    // Identity is name + domain + path (+ host-only in browsers), so other cookies with this name stay.
    const i = this.cookies.findIndex(o => o.name === c.name && o.host === c.host && o.path === c.path && o.hostOnly === c.hostOnly);
    if ('max-age' in a && Number(a['max-age']) <= 0) {
      if (i >= 0) this.cookies.splice(i, 1);
      return i >= 0 ? 'deleted' : 'nothing deleted';
    }
    c.created = i >= 0 ? this.cookies[i].created : this.clock++;   // a replacement keeps the first creation time
    if (i >= 0) this.cookies[i] = c; else this.cookies.push(c);
    return i >= 0 ? 'replaced' : 'stored';
  }

  // The Cookie request header: longer paths first, then earlier creation first.
  header(host, path) {
    return this.cookies.filter(c => (c.hostOnly ? host === c.host : domainMatch(host, c.host)) && pathMatch(path, c.path))
      .sort((x, y) => y.path.length - x.path.length || x.created - y.created).map(c => `${c.name}=${c.value}`).join('; ');
  }
}

export const pairs = header => header.split(';').map(s => s.trim()).filter(s => s.includes('='))
  .map(s => [s.slice(0, s.indexOf('=')), s.slice(s.indexOf('=') + 1)]);

export const firstWins = (header, name) => pairs(header).find(([k]) => k === name)?.[1];
export const lastWins = (header, name) => pairs(header).findLast(([k]) => k === name)?.[1];

// Read a cookie that must be unambiguous. Throws when the browser sent the name more than once.
export function readUnique(header, name) {
  const values = pairs(header).filter(([k]) => k === name).map(([, v]) => v);
  if (values.length > 1) throw new Error(`cookie ${name} sent ${values.length} times`);
  return values[0];
}

const HELP = 'help.books.localhost', BLOG = 'blog.books.localhost';
export const SCENARIOS = {
  'two paths': { steps: [[HELP, '/', 'lang=en; Path=/'], [HELP, '/account/', 'lang=kn; Path=/account']], read: 'lang' },
  'host first, then parent domain': { steps: [[HELP, '/', 'sid=own; Path=/'], [BLOG, '/', 'sid=planted; Path=/; Domain=books.localhost']], read: 'sid' },
  'parent domain first, then host': { steps: [[BLOG, '/', 'sid=planted; Path=/; Domain=books.localhost'], [HELP, '/', 'sid=own; Path=/']], read: 'sid' },
  'parent domain with a longer path': { steps: [[HELP, '/', 'sid=own; Path=/'], [BLOG, '/', 'sid=planted; Path=/account; Domain=books.localhost']], read: 'sid' },
  'delete without the Domain attribute': { steps: [[HELP, '/', 'lang=en; Path=/; Domain=books.localhost'], [HELP, '/', 'lang=; Path=/; Max-Age=0']], read: 'lang' },
  '__Host- name': { steps: [[HELP, '/', '__Host-sid=own; Path=/; Secure'], [BLOG, '/', '__Host-sid=planted; Path=/; Secure; Domain=books.localhost']], read: '__Host-sid' },
};
export const VISITS = [[HELP, '/'], [HELP, '/account/cases']];

export function model(name) {
  const jar = new Jar();
  const results = SCENARIOS[name].steps.map(s => jar.set(...s));
  return { results, headers: VISITS.map(([h, p]) => jar.header(h, p)) };
}

if (import.meta.url === pathToFileURL(process.argv[1] ?? '').href) {
  for (const [name, { read }] of Object.entries(SCENARIOS)) {
    const { results, headers } = model(name);
    console.log(`${name}: ${results.join(', ')}`);
    headers.forEach((h, i) => console.log(`  ${VISITS[i][1].padEnd(15)} Cookie: ${h || '(none)'} | first wins ${firstWins(h, read)} | last wins ${lastWins(h, read)}`));
  }
}
