// Expected-outcome checks for measure.mjs. Author: Sandeep Belgavi. Run: node events.check.mjs
// Runs the measurement (about 5 seconds) and asserts on what SEP-3415 and SDK 2.6.0 should do.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const out = JSON.parse(execFileSync(process.execPath, [fileURLToPath(new URL('./measure.mjs', import.meta.url))], { encoding: 'utf8' }));
const step = name => { const s = out.steps.find(x => x.step.startsWith(name)); assert.ok(s, name); return s.result; };
let n = 0; const t = (name, fn) => { fn(); n++; console.log('ok', n, name); };

t('SDK version is the pinned one', () => assert.equal(out.sdk, '2.6.0'));
t('a client with default negotiation cannot use the extension', () => assert.match(step('legacy negotiation'), /^CAPABILITY_NOT_SUPPORTED/));
t('events/list shows per-type delivery modes', () => assert.deepEqual(step('auto negotiation'), [{ name: 'case.created', delivery: ['poll'] }, { name: 'case.escalated', delivery: ['poll', 'push'] }]));
t('poll-only type is polled, deduplicated by eventId, after the 1 s poll interval', () => {
  const r = step('case.created (poll only)'); assert.equal(r.mode, 'poll'); assert.deepEqual(r.received.map(e => e.eventId), ['evt-1', 'evt-2']);
  assert.ok(r.received[0].afterMs >= 1000, String(r.received[0].afterMs)); assert.equal(r.cursorIsString, true); });
t('push is chosen when offered and arrives before the poll interval', () => {
  const r = step('case.escalated'); assert.equal(r.mode, 'push'); assert.deepEqual(r.received.map(e => e.eventId), ['esc-1', 'esc-2']); assert.ok(r.received[0].afterMs < 1000); });
t('a null cursor starts from now and returns no events', () => assert.deepEqual(step('raw events/poll, cursor null'), { events: 0, cursorType: 'string', nextPollMs: 1000, truncated: false, hasMore: false }));
t('maxEvents pages with hasMore', () => { assert.deepEqual(step('raw events/poll from that cursor').events, ['evt-3']); assert.equal(step('raw events/poll from that cursor').hasMore, true);
  assert.deepEqual(step('raw events/poll, next page'), { events: ['evt-4'], hasMore: false }); });
t('webhook verification: signature over the raw body, 5 minute freshness', () => {
  assert.equal(step('verifyWebhookRequest: valid').kind, 'event');
  assert.deepEqual([step('verifyWebhookRequest: body changed').status, step('verifyWebhookRequest: timestamp 10 minutes old').status], [401, 400]);
  assert.equal(step('verifyWebhookRequest: timestamp 4 minutes old').kind, 'event'); assert.equal(step('verifyWebhookRequest: timestamp 2 minutes ahead').kind, 'event'); });
console.log('all', n, 'passed');
