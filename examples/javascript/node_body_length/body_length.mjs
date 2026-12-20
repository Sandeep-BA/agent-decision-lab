// Announced body length against bytes written for encoded string writes. Author: Sandeep Belgavi.
// Loopback only. usage: node body_length.mjs
import http from 'node:http';
import net from 'node:net';

export const INPUTS = [
  ['clean base64', 'aGVsbG8gYm9va3M=', 'base64'],
  ['base64 with line breaks', 'aGVsbG8g\r\nYm9va3M=\r\n', 'base64'],
  ['base64url with a space', 'aGVsbG8g Ym9va3M', 'base64url'],
  ['hex with a bad tail', '68656c6c6fzz', 'hex'],
  ['utf8', 'héllo', 'utf8'],
];

const listen = handler => new Promise(resolve => { const s = http.createServer(handler).listen(0, '127.0.0.1', () => resolve(s)); });

function raw(port, requests, wait = 250) {
  return new Promise(resolve => {
    const socket = net.connect(port, '127.0.0.1'); let out = Buffer.alloc(0);
    socket.on('data', d => { out = Buffer.concat([out, d]); });
    socket.on('error', () => {});
    socket.write(requests);
    setTimeout(() => { socket.destroy(); resolve(out); }, wait);
  });
}

// Returns what the server announced and how many body bytes followed.
export async function announced(text, encoding, how) {
  const server = await listen((req, res) => { if (how === 'write') { res.write(text, encoding); res.end(); } else res.end(text, encoding); });
  const reply = await raw(server.address().port, 'GET / HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n');
  server.closeAllConnections(); server.close();
  const split = reply.indexOf('\r\n\r\n'), head = reply.subarray(0, split).toString('latin1'), body = reply.subarray(split + 4);
  if (how === 'end') return { said: Number(/content-length: (\d+)/i.exec(head)[1]), sent: body.length };
  const line = body.indexOf('\r\n'), end = body.lastIndexOf('\r\n0\r\n\r\n');
  return { said: parseInt(body.subarray(0, line).toString(), 16), sent: end - line - 2 };
}

// A normal client reads the body; the second response shares the connection.
export async function client(text, encoding, how) {
  const server = await listen((req, res) => { if (how === 'write') { res.write(text, encoding); res.end(); } else res.end(text, encoding); });
  try { return 'read ' + JSON.stringify(await (await fetch(`http://127.0.0.1:${server.address().port}/`, { signal: AbortSignal.timeout(1500) })).text()); }
  catch (e) { return e.name === 'TimeoutError' ? 'waits until its timeout' : `error: ${e.cause?.code ?? e.cause?.name ?? e.name}`; }
  finally { server.closeAllConnections(); server.close(); }
}

// Two pipelined requests on one connection: does the next response start where the first one says it ends?
export async function nextResponse(text, encoding) {
  const server = await listen((req, res) => { if (req.url === '/a') res.end(text, encoding); else res.end('second'); });
  const one = p => `GET ${p} HTTP/1.1\r\nHost: localhost\r\n\r\n`;
  const reply = await raw(server.address().port, one('/a') + one('/b'));
  server.closeAllConnections(); server.close();
  const split = reply.indexOf('\r\n\r\n'), length = Number(/content-length: (\d+)/i.exec(reply.subarray(0, split).toString('latin1'))[1]);
  return reply.subarray(split + 4 + length, split + 4 + length + 12).toString('latin1');
}

if (process.argv[1]?.endsWith('body_length.mjs')) {
  console.log('node', process.version);
  for (const [name, text, encoding] of INPUTS) {
    const w = await announced(text, encoding, 'write'), e = await announced(text, encoding, 'end');
    console.log(`${name.padEnd(25)} write: said ${w.said} sent ${w.sent}   end: said ${e.said} sent ${e.sent}`);
  }
  const [, text, encoding] = INPUTS[1];
  console.log('fetch after write():', await client(text, encoding, 'write'));
  console.log('fetch after end():  ', await client(text, encoding, 'end'));
  console.log('next response begins with', JSON.stringify(await nextResponse(text, encoding)));
  process.exit(0);
}
