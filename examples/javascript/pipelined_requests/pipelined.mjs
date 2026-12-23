// How a node:http server treats pipelined requests that arrive in one TCP write.
// Author: Sandeep Belgavi. Runs unchanged on Node.js and Deno. Synthetic requests only.
// Each handler "reserves" a copy for an order (a counter), so the output shows which
// requests had a side effect although nobody could receive the answer.
// Usage: node pipelined.mjs    or    deno run --allow-net pipelined.mjs
import http from 'node:http';
import net from 'node:net';

const req = (path, conn) => `GET ${path} HTTP/1.1\r\nHost: localhost\r\nConnection: ${conn}\r\n\r\n`;
const three = req('/reserve/a', 'keep-alive') + req('/reserve/b', 'keep-alive') + req('/reserve/c', 'close');

export const scenarios = {
  plain: { wire: three, action: null, guard: false },
  close_first: { wire: req('/reserve/a', 'close') + req('/reserve/b', 'keep-alive') + req('/reserve/c', 'close'), action: null, guard: false },
  destroy_in_first: { wire: three, action: 'destroy', guard: false },
  destroy_in_first_guarded: { wire: three, action: 'destroy', guard: true },
  emit_close_in_first: { wire: three, action: 'emit-close', guard: false },
};

export function run(name, { wire, action, guard }) {
  return new Promise((resolve) => {
    const handled = [], reserved = [];
    let afterFree = 0;
    const server = http.createServer((rq, rs) => {
      handled.push(rq.url);
      // The guard: a request whose connection is already gone has no one to answer, so skip the side effect.
      if (guard && (rq.socket.destroyed || rs.writableEnded)) return;
      if (handled.length === 1 && action === 'destroy') { reserved.push(rq.url); rq.socket.destroy(); return; }
      if (handled.length === 1 && action === 'emit-close') {
        // The reproduction from the Deno issue: a close event while the parser still has input.
        const parser = rq.socket.parser;
        rq.socket.emit('close');
        if (parser) parser.onIncoming = () => { afterFree++; };
      }
      reserved.push(rq.url);
      rs.end('ok ' + rq.url + '\n');
    });
    const sockets = new Set();
    server.on('connection', (s) => sockets.add(s));
    server.listen(0, '127.0.0.1', () => {
      let got = '';
      const c = net.connect(server.address().port, '127.0.0.1');
      c.on('data', (d) => { got += d.toString('latin1'); });
      c.on('error', () => {});
      const finish = () => {
        for (const s of sockets) s.destroy(); // the emit-close case leaves the server side open
        try { server.close(); } catch { /* already half closed */ }
        resolve({ scenario: name, handlers: handled, side_effects: reserved, responses: (got.match(/HTTP\/1\.1 \d{3}/g) || []).length, freed_parser_deliveries: afterFree });
      };
      c.on('close', () => setTimeout(finish, 50));
      setTimeout(() => c.destroy(), 1500);
      c.write(wire);
    });
  });
}

export async function all() {
  const out = [];
  for (const [k, v] of Object.entries(scenarios)) out.push(await run(k, v));
  const runtime = typeof Deno !== 'undefined' ? 'deno ' + Deno.version.deno : 'node ' + process.versions.node;
  return { runtime, results: out };
}
