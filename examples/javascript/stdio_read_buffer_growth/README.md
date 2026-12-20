# stdio_read_buffer_growth

**Author: Sandeep Belgavi**

Companion to the guide *MCP TypeScript SDK 2.6 Reads Large stdio Messages in Linear Time* on aicassindra.com
(https://aicassindra.com/blogs/mcp/mcp_typescript_sdk_2_6_stdio_read_buffer_linear.html).

`growth.mjs` counts the bytes copied and scanned by three ways of collecting one newline-terminated message. `measure.mjs` sends real messages through `StdioServerTransport` of the installed SDK over in-memory streams and reports times and allocated buffer bytes.

Files: growth.mjs, measure.mjs, growth.check.mjs, package.json, expected_output.txt, .env.example.

## Prerequisites

Node.js 20 or newer; recorded with Node.js 22.17.0 on Windows 11 and @modelcontextprotocol/server 2.5.0 and 2.6.0.

## Run

```
node growth.mjs
npm install
node measure.mjs 21
node --test growth.check.mjs
npm install --no-save @modelcontextprotocol/server@2.5.0
node measure.mjs 21
```

## Expected output

```
size    chunks  strategy  copied MiB  scanned MiB  copies per byte
 1 MiB      16  concat          8.44         8.50             8.44
 1 MiB      16  grow            1.94         1.00             1.94
 1 MiB      16  list            1.00         1.00             1.00
 2 MiB      32  concat         32.94        33.00            16.47
 2 MiB      32  grow            3.94         2.00             1.97
 2 MiB      32  list            2.00         2.00             1.00
 4 MiB      64  concat        129.94       130.00            32.48
 4 MiB      64  grow            7.94         4.00             1.98
 4 MiB      64  list            4.00         4.00             1.00
 8 MiB     128  concat        515.94       516.00            64.49
 8 MiB     128  grow           15.94         8.00             1.99
 8 MiB     128  list            8.00         8.00             1.00

server package 2.5.0 node v22.17.0
1 MiB  median 6.5 ms  min 5.5  max 10.2
2 MiB  median 23.1 ms  min 21.2  max 27.5
4 MiB  median 79.1 ms  min 69.4  max 206.0
8 MiB  median 700.9 ms  min 627.1  max 903.8
1 MiB  buffers allocated 8.44 MiB
8 MiB  buffers allocated 515.94 MiB
11 MiB rejected: ReadBuffer exceeded maximum size of 10485760 bytes

server package 2.6.0 node v22.17.0
1 MiB  median 3.0 ms  min 2.6  max 5.2
2 MiB  median 5.9 ms  min 5.1  max 8.5
4 MiB  median 11.8 ms  min 10.1  max 20.8
8 MiB  median 21.7 ms  min 19.5  max 27.2
1 MiB  buffers allocated 1.94 MiB
8 MiB  buffers allocated 15.94 MiB
11 MiB rejected: ReadBuffer exceeded maximum size of 10485760 bytes
```

## Tests

Five checks: the closed formula for concat, a bound of three copies per byte for doubling, the growth ratios, a message in one chunk, and the model against the buffers that the installed SDK allocates. The last one is skipped before `npm install`.

## Limitations

- In-memory streams; a real pipe picks its own chunk sizes.
- Times come from one laptop and include JSON parsing and schema validation.
- The client transport and the 1.x package were not measured.
