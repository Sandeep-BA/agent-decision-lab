// Synthetic Belgavi's Book Store help-desk MCP server with two event types (SEP-3415). Author: Sandeep Belgavi.
import { McpServer } from '@modelcontextprotocol/server';
import { EventsExtension } from '@modelcontextprotocol/server/ext/events';
import { serveStdio } from '@modelcontextprotocol/server/stdio';
import * as z from 'zod/v4';

const events = new EventsExtension({ defaultNextPollMs: 1000, pollSubscriptionTtlMs: 60000, heartbeatMs: 2000 });
const payload = z.object({ caseId: z.string(), subject: z.string() });
const created = events.registerEvent('case.created', { emitOnly: true, description: 'A help-desk case was opened', payloadSchema: payload, delivery: { push: false, webhook: false } });
const escalated = events.registerEvent('case.escalated', { emitOnly: true, description: 'A case was escalated', payloadSchema: payload });

function buildServer() {
  const mcp = new McpServer({ name: 'book-store-desk', version: '1.0.0' }, { extensions: [events] });
  mcp.registerTool('emit_case_event', {
    description: 'Test hook: emit a case event',
    inputSchema: z.object({ type: z.enum(['created', 'escalated']), eventId: z.string(), caseId: z.string(), subject: z.string() })
  }, async ({ type, eventId, caseId, subject }) => {
    await (type === 'created' ? created : escalated).emit({ eventId, data: { caseId, subject } });
    return { content: [{ type: 'text', text: 'emitted ' + eventId }] };
  });
  return mcp;
}
void serveStdio(buildServer);
