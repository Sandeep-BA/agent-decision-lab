// MCP TypeScript SDK probe: structuredContent-only results and trace context in _meta. Author: Sandeep Belgavi.
// In-memory transport only; synthetic book-store tool. Run with: node probe.mjs [otel]
import { McpServer, InMemoryTransport } from '@modelcontextprotocol/server';
import { Client } from '@modelcontextprotocol/client';
import * as z from 'zod';

import { readFileSync } from 'node:fs';
const sdkVersion = JSON.parse(readFileSync(new URL('./node_modules/@modelcontextprotocol/server/package.json', import.meta.url))).version;
const useOtel = process.argv.includes('otel');
let exporter;
if (useOtel) {
  const { trace, propagation, context } = await import('@opentelemetry/api');
  const { BasicTracerProvider, InMemorySpanExporter, SimpleSpanProcessor } = await import('@opentelemetry/sdk-trace-base');
  const { W3CTraceContextPropagator } = await import('@opentelemetry/core');
  const { AsyncLocalStorageContextManager } = await import('@opentelemetry/context-async-hooks');
  exporter = new InMemorySpanExporter();
  trace.setGlobalTracerProvider(new BasicTracerProvider({ spanProcessors: [new SimpleSpanProcessor(exporter)] }));
  propagation.setGlobalPropagator(new W3CTraceContextPropagator());
  context.setGlobalContextManager(new AsyncLocalStorageContextManager().enable());
}

const seenMeta = [];
const server = new McpServer({ name: 'book-store-returns', version: '1.0.0' }, useOtel ? { openTelemetry: true } : {});
server.registerTool('return_status', {
  description: 'Status of a book return case (synthetic).',
  inputSchema: z.object({ caseId: z.string() }),
  outputSchema: z.object({ caseId: z.string(), status: z.string(), refundDue: z.number() }),
}, async ({ caseId }, ctx) => {
  seenMeta.push(ctx?.mcpReq?._meta ?? null);
  return { structuredContent: { caseId, status: 'awaiting_return', refundDue: 18.5 } };
});
server.registerTool('return_status_empty_content', {
  description: 'Same, but returns content: [] explicitly.',
  inputSchema: z.object({ caseId: z.string() }),
  outputSchema: z.object({ caseId: z.string(), status: z.string(), refundDue: z.number() }),
}, async ({ caseId }) => ({ content: [], structuredContent: { caseId, status: 'awaiting_return', refundDue: 18.5 } }));

const [ct, st] = InMemoryTransport.createLinkedPair();
await server.connect(st);
const client = new Client({ name: 'probe-client', version: '1.0.0' }, useOtel ? { openTelemetry: true } : {});
await client.connect(ct);

const r1 = await client.callTool({ name: 'return_status', arguments: { caseId: 'CASE-4102' } });
const r2 = await client.callTool({ name: 'return_status_empty_content', arguments: { caseId: 'CASE-4102' } });
console.log(JSON.stringify({
  sdkVersion, otel: useOtel,
  structuredOnly_content: r1.content,
  explicitEmpty_content: r2.content,
  serverSawMeta: seenMeta[0],
  spans: exporter ? exporter.getFinishedSpans().map(s => ({ name: s.name, kind: s.kind, traceId: s.spanContext().traceId.slice(0, 8) })) : null,
}, null, 1));
await client.close();
