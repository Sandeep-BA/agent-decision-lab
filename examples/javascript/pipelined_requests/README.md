# pipelined_requests

**Author: Sandeep Belgavi**

Companion to the guide *Pipelined HTTP Requests Still Run After the Socket Is Destroyed* on aicassindra.com
(https://aicassindra.com/blogs/networking/http_pipelining_freed_parser_deno_2_9_10.html).

`pipelined.mjs` sends three HTTP/1.1 requests in one TCP write to a `node:http` server whose handlers record a side effect (a reserved copy), and shows what happens when the first request asks to close, when the first handler destroys the socket, and when the socket gets a close event while the parser still has input (the reproduction from Deno issue 37398). A guarded variant checks `req.socket.destroyed` before the side effect.

Files: pipelined.mjs, run.mjs, pipelined.check.mjs, expected_output_node22.json, expected_output_deno2.9.9.json, expected_output_deno2.9.10.json, .env.example.

## Prerequisites

Node.js 18 or newer, no packages; recorded with Node.js 22.17.0 on Windows 11. The Deno runs used the official release binaries of Deno 2.9.9 and 2.9.10 (sha256 checked against the release files).

## Run

```
node run.mjs
deno run --allow-net run.mjs
node --test pipelined.check.mjs
```

## Expected output

```
{
 "runtime": "deno 2.9.10",
 "results": [
  {
   "scenario": "plain",
   "handlers": [
    "/reserve/a",
    "/reserve/b",
    "/reserve/c"
   ],
   "side_effects": [
    "/reserve/a",
    "/reserve/b",
    "/reserve/c"
   ],
   "responses": 3,
   "freed_parser_deliveries": 0
  },
  {
   "scenario": "close_first",
   "handlers": [
    "/reserve/a"
   ],
   "side_effects": [
    "/reserve/a"
   ],
   "responses": 1,
   "freed_parser_deliveries": 0
  },
  {
   "scenario": "destroy_in_first",
   "handlers": [
    "/reserve/a",
    "/reserve/b",
    "/reserve/c"
   ],
   "side_effects": [
    "/reserve/a",
    "/reserve/b",
    "/reserve/c"
   ],
   "responses": 0,
   "freed_parser_deliveries": 0
  },
  {
   "scenario": "destroy_in_first_guarded",
   "handlers": [
    "/reserve/a",
    "/reserve/b",
    "/reserve/c"
   ],
   "side_effects": [
    "/reserve/a"
   ],
   "responses": 0,
   "freed_parser_deliveries": 0
  },
  {
   "scenario": "emit_close_in_first",
   "handlers": [
    "/reserve/a"
   ],
   "side_effects": [
    "/reserve/a"
   ],
   "responses": 0,
   "freed_parser_deliveries": 0
  }
 ]
}
```

## Tests

Five tests on the running Node.js: three answers for plain pipelining, one for `Connection: close`, three side effects and no answers after `socket.destroy()`, one side effect with the guard, and the recorded runs (freed-parser deliveries 2 on Deno 2.9.9 and Node.js 22.17.0, 0 on Deno 2.9.10).

## Limitations

- One connection on localhost and synthetic GET requests; timing on a real network can split the write.
- The emit-close case reproduces an internal state through a private field (`socket.parser`); it is a test of the runtime, not a pattern for application code.
- Node.js 24 was not measured here.
