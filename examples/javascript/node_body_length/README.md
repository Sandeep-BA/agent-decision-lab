# node_body_length

**Author: Sandeep Belgavi**

Companion to the guide *Node.js 26.15.1 Fixes Wrong Body Lengths for base64 and hex Writes* on aicassindra.com
(https://aicassindra.com/blogs/networking/nodejs_26_15_1_base64_hex_body_length.html).

`body_length.mjs` starts loopback HTTP servers that answer with an encoded string and compares the announced body length with the bytes that follow. It also shows what `fetch` and the next response on the same connection make of it. `odd_hex.mjs` writes a hex string of odd length in a child process.

Files: body_length.mjs, odd_hex.mjs, body_length.check.mjs, expected_output.txt, .env.example.

## Prerequisites

Node.js 22 or newer, no packages. Recorded with the official Windows x64 builds of 26.15.0, 26.15.1, 24.24.0 and 22.24.0.

## Run

```
node body_length.mjs
node odd_hex.mjs
node --test body_length.check.mjs
```

## Expected output

```
node v26.15.0
clean base64              write: said 11 sent 11   end: said 11 sent 11
base64 with line breaks   write: said 15 sent 11   end: said 15 sent 11
base64url with a space    write: said 12 sent 11   end: said 12 sent 11
hex with a bad tail       write: said 6 sent 5   end: said 6 sent 5
utf8                      write: said 6 sent 6   end: said 6 sent 6
fetch after write(): error: HTTPParserError
fetch after end():   waits until its timeout
next response begins with "/1.1 200 OK\r"
write body "hell"
end   body "hell"
# pass 1 # fail 3 

node v26.15.1
clean base64              write: said 11 sent 11   end: said 11 sent 11
base64 with line breaks   write: said 11 sent 11   end: said 11 sent 11
base64url with a space    write: said 11 sent 11   end: said 11 sent 11
hex with a bad tail       write: said 5 sent 5   end: said 5 sent 5
utf8                      write: said 6 sent 6   end: said 6 sent 6
fetch after write(): read "hello books"
fetch after end():   read "hello books"
next response begins with "HTTP/1.1 200"
write body "hell"
end   body "hell"
# pass 4 # fail 0 

node v24.24.0
clean base64              write: said 11 sent 11   end: said 11 sent 11
base64 with line breaks   write: said 15 sent 11   end: said 15 sent 11
base64url with a space    write: said 12 sent 11   end: said 12 sent 11
hex with a bad tail       write: said 6 sent 5   end: said 6 sent 5
utf8                      write: said 6 sent 6   end: said 6 sent 6
fetch after write(): error: HTTPParserError
fetch after end():   waits until its timeout
next response begins with "/1.1 200 OK\r"
write body "hell"
end   body "hell"
# pass 1 # fail 3 

node v22.24.0
clean base64              write: said 11 sent 11   end: said 11 sent 11
base64 with line breaks   write: said 15 sent 11   end: said 15 sent 11
base64url with a space    write: said 12 sent 11   end: said 12 sent 11
hex with a bad tail       write: said 6 sent 5   end: said 6 sent 5
utf8                      write: said 6 sent 6   end: said 6 sent 6
fetch after write(): error: HPE_INVALID_CHUNK_SIZE
fetch after end():   waits until its timeout
next response begins with "/1.1 200 OK\r"
write process aborted: Assertion failed: str->Length() % 2 == 0 && "invalid hex string length"
end   process aborted: Assertion failed: str->Length() % 2 == 0 && "invalid hex string length"
# pass 1 # fail 3
```

## Tests

Four checks. All pass on 26.15.1. On the other three versions three of them fail, as expected, and only the one that decodes to a Buffer first passes.

## Limitations

- HTTP/1.1 on loopback only; HTTP/2 was not tried.
- `odd_hex.mjs` aborts its child process on purpose on Node.js 22, which may write a crash report.
- The recorded output joins four runs.
