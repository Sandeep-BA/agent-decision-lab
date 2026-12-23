// Tests for pipelined.mjs on the running Node.js. Author: Sandeep Belgavi. Run: node --test pipelined.check.mjs
import test, { after } from 'node:test';
import assert from 'node:assert';
import { readFileSync } from 'node:fs';
import { run, scenarios } from './pipelined.mjs';

const recorded = (f) => JSON.parse(readFileSync(new URL(f, import.meta.url), 'utf8')).results;
after(() => setTimeout(() => process.exit(process.exitCode ?? 0), 100).unref());

test('plain pipelining answers all three requests in order', async () => {
  const r = await run('plain', scenarios.plain);
  assert.deepStrictEqual([r.handlers.length, r.responses], [3, 3]);
});

test('Connection: close on the first request stops the rest', async () => {
  const r = await run('close_first', scenarios.close_first);
  assert.deepStrictEqual([r.handlers, r.responses], [['/reserve/a'], 1]);
});

test('destroying the socket in the first handler still runs the other handlers', async () => {
  const r = await run('destroy_in_first', scenarios.destroy_in_first);
  assert.deepStrictEqual([r.side_effects.length, r.responses], [3, 0]);
});

test('the guard skips side effects for requests whose connection is gone', async () => {
  const r = await run('destroy_in_first_guarded', scenarios.destroy_in_first_guarded);
  assert.deepStrictEqual([r.handlers.length, r.side_effects, r.responses], [3, ['/reserve/a'], 0]);
});

test('recorded runs: only Deno 2.9.10 stops delivering to the freed parser', () => {
  const last = (f) => recorded(f).find((x) => x.scenario === 'emit_close_in_first').freed_parser_deliveries;
  assert.deepStrictEqual([last('./expected_output_deno2.9.9.json'), last('./expected_output_deno2.9.10.json'), last('./expected_output_node22.json')], [2, 0, 2]);
  for (const f of ['./expected_output_deno2.9.9.json', './expected_output_deno2.9.10.json', './expected_output_node22.json']) {
    const g = recorded(f).find((x) => x.scenario === 'destroy_in_first_guarded');
    assert.deepStrictEqual(g.side_effects, ['/reserve/a'], f);
  }
});
