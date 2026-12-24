// Measure the MCP Events extension (SEP-3415) with TypeScript SDK 2.6.0 over stdio. Author: Sandeep Belgavi.
// Run: node measure.mjs > measured.json
// A synthetic Belgavi's Book Store help desk; nothing leaves the machine.
import { Client } from '@modelcontextprotocol/client';
import { StdioClientTransport } from '@modelcontextprotocol/client/stdio';
import { EventsClientExtension, verifyWebhookRequest, generateWebhookSecret } from '@modelcontextprotocol/client/ext/events';
import { createHmac } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import * as z from 'zod/v4';

const out = { sdk: JSON.parse(readFileSync(new URL('./node_modules/@modelcontextprotocol/client/package.json', import.meta.url), 'utf8')).version, node: process.version, steps: [] };
const log = (step, result) => out.steps.push({ step, result });

async function connect(negotiation) {
  const ext = new EventsClientExtension({ pollIntervalFloorMs: 1000 });
  const client = new Client({ name: 'desk-agent', version: '1.0.0' }, { ...(negotiation ? { versionNegotiation: negotiation } : {}), extensions: [ext] });
  await client.connect(new StdioClientTransport({ command: process.execPath, args: [fileURLToPath(new URL('./events_server.mjs', import.meta.url))] }));
  return { client, ext };
}

// 1. Default client (legacy negotiation): the extension is not available.
{
  const { client, ext } = await connect(null);
  try { await ext.list(); log('legacy negotiation: events/list', 'ok'); }
  catch (e) { log('legacy negotiation: events/list', e.code + ': ' + e.message.slice(0, 110)); }
  await client.close();
}

const { client, ext } = await connect({ mode: 'auto' });
const listed = await ext.list();
log('auto negotiation: events/list', listed.events.map(e => ({ name: e.name, delivery: e.delivery })));

const emit = (type, eventId, caseId, subject) => client.callTool({ name: 'emit_case_event', arguments: { type, eventId, caseId, subject } });

async function run(name, type, emits, want) {
  const sub = await ext.subscribe({ name, arguments: {} });
  const it = sub[Symbol.asyncIterator]();
  const t0 = Date.now();
  const pending = it.next();
  await new Promise(r => setTimeout(r, 300));
  for (const [id, cid, s] of emits) await emit(type, id, cid, s);
  const got = [];
  let next = pending;
  while (got.length < want) {
    const r = await Promise.race([next, new Promise(res => setTimeout(() => res({ timeout: true }), 4000))]);
    if (r.timeout || r.done) break;
    got.push({ eventId: r.value.eventId, caseId: r.value.data.caseId, afterMs: Date.now() - t0 });
    next = it.next();
  }
  const res = { mode: sub.deliveryMode, received: got, cursorIsString: typeof sub.cursor === 'string' };
  await sub.cancel();
  return res;
}
log('case.created (poll only): emits evt-1, evt-2, evt-2 again', await run('case.created', 'created',
  [['evt-1', 'CASE-6101', 'Refund for a damaged atlas'], ['evt-2', 'CASE-6102', 'Late garden book'], ['evt-2', 'CASE-6102', 'Late garden book, repeated']], 3));
log('case.escalated (all modes offered, no webhook configured)', await run('case.escalated', 'escalated',
  [['esc-1', 'CASE-6103', 'Geetha asks for a manager'], ['esc-2', 'CASE-6104', 'Jenya reports a wrong edition']], 2));

const raw = await client.request({ method: 'events/poll', params: { name: 'case.created', arguments: {}, cursor: null } }, z.any());
log('raw events/poll, cursor null', { events: raw.events.length, cursorType: typeof raw.cursor, nextPollMs: raw.nextPollMs, truncated: raw.truncated, hasMore: raw.hasMore });
await emit('created', 'evt-3', 'CASE-6105', 'Hansini wants gift wrap');
await emit('created', 'evt-4', 'CASE-6106', 'Tanishka asks about a preorder');
const raw2 = await client.request({ method: 'events/poll', params: { name: 'case.created', arguments: {}, cursor: raw.cursor, maxEvents: 1 } }, z.any());
log('raw events/poll from that cursor, maxEvents 1', { events: raw2.events.map(e => e.eventId), hasMore: raw2.hasMore, nextPollMs: raw2.nextPollMs });
const raw3 = await client.request({ method: 'events/poll', params: { name: 'case.created', arguments: {}, cursor: raw2.cursor } }, z.any());
log('raw events/poll, next page', { events: raw3.events.map(e => e.eventId), hasMore: raw3.hasMore });
await client.close();

// 2. Webhook signature verification (Standard Webhooks scheme) with the SDK helper.
const PREFIX = 'wh' + 'sec_';  // Standard Webhooks secret prefix
const secret = generateWebhookSecret();
const key = Buffer.from(secret.slice(PREFIX.length), 'base64');
const now = Math.floor(Date.now() / 1000);
function signed(body, { id = 'msg_1', ts = now, tamper = false } = {}) {
  const sig = createHmac('sha256', key).update(`${id}.${ts}.${body}`).digest('base64');
  return new Request('https://hooks.example/desk', { method: 'POST', headers: { 'content-type': 'application/json', 'webhook-id': id, 'webhook-timestamp': String(ts), 'webhook-signature': `v1,${sig}`, 'x-mcp-subscription-id': 'sub_1' }, body: tamper ? body.replace('6101', '6199') : body });
}
const body = JSON.stringify({ eventId: 'evt-1', name: 'case.created', timestamp: '2026-12-24T06:00:00Z', data: { caseId: 'CASE-6101', subject: 'Refund' }, cursor: 'c1' });
for (const [label, opts] of [['valid', {}], ['body changed after signing', { tamper: true }], ['timestamp 10 minutes old', { ts: now - 600 }], ['timestamp 4 minutes old', { ts: now - 240 }], ['timestamp 2 minutes ahead', { ts: now + 120 }]]) {
  try { const v = await verifyWebhookRequest(signed(body, opts), { forSubscription: id => id === 'sub_1' ? [secret] : undefined, pending: () => [] }); log('verifyWebhookRequest: ' + label, { kind: v.kind, status: v.response ? v.response.status : null, eventId: v.event ? v.event.eventId : null, webhookId: v.webhookId ?? null }); }
  catch (e) { log('verifyWebhookRequest: ' + label, { ok: false, error: (e.code ?? e.constructor.name) + ': ' + e.message.slice(0, 120) }); }
}
console.log(JSON.stringify(out, null, 1));
process.exit(0);
