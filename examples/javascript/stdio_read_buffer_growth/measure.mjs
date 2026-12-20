// Time one large tools/call message through StdioServerTransport. Author: Sandeep Belgavi.
// usage: node measure.mjs [repeats]     Uses the installed @modelcontextprotocol/server. No server is contacted.
import { createRequire } from 'node:module';
import { PassThrough } from 'node:stream';
import { StdioServerTransport } from '@modelcontextprotocol/server/stdio';

const CHUNK = 64 * 1024;
const version = createRequire(import.meta.url)('./node_modules/@modelcontextprotocol/server/package.json').version;

export function message(bytes) {
  const wrap = text => JSON.stringify({ jsonrpc: '2.0', id: 1, method: 'tools/call', params: { name: 'attach', arguments: { text } } }) + '\n';
  return Buffer.from(wrap('x'.repeat(bytes - wrap('').length)));
}

export async function send(bytes, options) {
  const input = new PassThrough({ highWaterMark: 2 ** 30 }), output = new PassThrough();
  const transport = new StdioServerTransport(input, output, options);
  const data = message(bytes);
  const arrived = new Promise((resolve, reject) => { transport.onmessage = resolve; transport.onerror = reject; });
  arrived.catch(() => {});
  await transport.start();
  const start = performance.now();
  for (let i = 0; i < data.length; i += CHUNK) input.write(data.subarray(i, i + CHUNK));
  try { const m = await arrived; return { ms: performance.now() - start, length: m.params.arguments.text.length }; }
  finally { await transport.close(); }
}

// Bytes that Buffer.concat and Buffer.allocUnsafe hand out while one message is read.
export async function allocated(bytes) {
  const { concat, allocUnsafe } = Buffer;
  let total = 0, inConcat = false;            // concat calls allocUnsafe itself; count that buffer once
  Buffer.concat = (...a) => { inConcat = true; try { const b = concat.apply(Buffer, a); total += b.length; return b; } finally { inConcat = false; } };
  Buffer.allocUnsafe = n => { if (!inConcat) total += n; return allocUnsafe.call(Buffer, n); };
  try { await send(bytes); } finally { Buffer.concat = concat; Buffer.allocUnsafe = allocUnsafe; }
  return total;
}

if (process.argv[1]?.endsWith('measure.mjs')) {
  const repeats = Number(process.argv[2] ?? 11), MB = 2 ** 20;
  console.log('server package', version, 'node', process.version);
  for (let i = 0; i < 5; i++) await send(MB);
  for (const mb of [1, 2, 4, 8]) {
    const times = [];
    for (let i = 0; i < repeats; i++) times.push((await send(mb * MB)).ms);
    times.sort((a, b) => a - b);
    console.log(`${mb} MiB  median ${times[repeats >> 1].toFixed(1)} ms  min ${times[0].toFixed(1)}  max ${times.at(-1).toFixed(1)}`);
  }
  for (const mb of [1, 8]) console.log(`${mb} MiB  buffers allocated ${((await allocated(mb * MB)) / MB).toFixed(2)} MiB`);
  try { await send(11 * MB); console.log('11 MiB accepted'); } catch (e) { console.log('11 MiB rejected:', e.message); }
}
