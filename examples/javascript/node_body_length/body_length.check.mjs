// Author: Sandeep Belgavi. Passes on Node.js 26.15.1; three tests fail on purpose on 26.15.0 and earlier.
import test from 'node:test';
import assert from 'node:assert/strict';
import { INPUTS, announced, client, nextResponse } from './body_length.mjs';

const broken = INPUTS[1];

test('announced length equals the decoded bytes', async () => {
  for (const [name, text, encoding] of INPUTS) for (const how of ['write', 'end']) {
    const { said, sent } = await announced(text, encoding, how);
    assert.equal(sent, Buffer.from(text, encoding).length, name);
    assert.equal(said, sent, `${name} ${how}`);
  }
});

test('a client can read base64 with line breaks', async () => {
  for (const how of ['write', 'end']) assert.equal(await client(broken[1], broken[2], how), 'read "hello books"');
});

test('the next response on the connection is not cut', async () => {
  assert.ok((await nextResponse(broken[1], broken[2])).startsWith('HTTP/1.1'));
});

test('decoding first is right on every version', async () => {
  for (const how of ['write', 'end']) assert.equal(await client(Buffer.from(broken[1], broken[2]), undefined, how), 'read "hello books"');
});
