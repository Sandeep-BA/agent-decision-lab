# mcp_events_delivery

**Author: Sandeep Belgavi**

Companion to the guide *MCP Events Extension: Poll, Push and Webhook Delivery Measured* on aicassindra.com
(https://aicassindra.com/blogs/mcp/mcp_events_extension_delivery_modes.html).

`events_server.mjs` is a synthetic help-desk MCP server with two event types (SEP-3415 Events extension); `measure.mjs` starts it over stdio with TypeScript SDK 2.6.0, lists events with legacy and automatic version negotiation, subscribes by poll and push, pages `events/poll` with `maxEvents`, and checks webhook signatures with `verifyWebhookRequest`. `measured.json` is a recorded run.

All data is synthetic (Belgavi's Book Store). No secrets are needed: `.env.example` is empty on purpose.

Files: events_server.mjs, measure.mjs, events.check.mjs, measured.json, package.json, package-lock.json, .env.example.

## Prerequisites

Node.js 20 or newer; recorded with Node.js 22.17.0 on Windows 11. Dependencies are pinned in package.json: @modelcontextprotocol/client, server and core 2.6.0, zod 4.6.7.

## Run

```
npm ci
node measure.mjs
node events.check.mjs
```

## Expected output

See `measured.json` for a recorded run; `events.check.mjs` asserts on it.

## Tests

Eight checks (about five seconds, because they run the measurement): pinned version, negotiation failure without versionNegotiation, delivery modes per event type, poll interval and duplicate suppression, push, the null-cursor rule, paging with hasMore, and webhook verification (tampered body 401, ten-minute-old timestamp 400, four minutes old and two minutes ahead accepted).

## Limitations

- The Events extension is experimental in SDK 2.6.0; names may change.
- Webhook delivery is not exercised end to end: it needs an authenticated principal and a public https endpoint. Only signature verification is measured.
- Timings are from one machine and show the mechanism, not performance.
