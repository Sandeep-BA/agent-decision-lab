/* Decode base64 only if it is the one normal spelling of its bytes. Author: Sandeep Belgavi. */
'use strict';
function decodeStrict(text) {
  const bytes = Buffer.from(text, 'base64');
  // Encoding again must give the same text; this also rejects spaces, missing padding and unused bits.
  if (bytes.toString('base64') !== text) throw new Error('not canonical base64');
  return bytes;
}
module.exports = { decodeStrict };
