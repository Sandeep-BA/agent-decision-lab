// Author: Sandeep Belgavi. Expected behaviour: on Node.js 24.23.0 and later the child inherits config-file grants.
// Usage: node permissions.check.cjs [path-to-node]
'use strict';
const assert = require('node:assert/strict');
const { out } = require('./run.cjs');
const ver = out.command_line_only.node;
const [maj, min] = ver.slice(1).split('.').map(Number);
const modern = maj > 24 || (maj === 24 && min >= 23);
// Command-line grants reach the child on both lines measured (24.22.0 and 24.23.0).
assert.deepEqual(out.command_line_only.child, { permission: true, read: true, write: false, spawn: true, wrote: false, err: 'ERR_ACCESS_DENIED' });
if (modern) {
  for (const k of ['config_file_only', 'permission_flag_plus_config']) {
    assert.equal(out[k].parentPermission, true, k);
    assert.equal(out[k].parentWrite, 'ERR_ACCESS_DENIED', k);
    assert.deepEqual(out[k].child, { permission: true, read: true, write: false, spawn: true, wrote: false, err: 'ERR_ACCESS_DENIED' }, k);
  }
  assert.deepEqual(out.experimental_flag_plus_config.child, out.command_line_only.child, 'the experimental alias behaves the same');
} else {
  assert.ok(out.config_file_only.error, 'before 24.23.0 --config-file is not a stable option');
  // The child gets the permission model but none of the grants that came from the file.
  assert.deepEqual(out.experimental_flag_plus_config.child, { permission: true, read: false, write: false, spawn: false, wrote: false, err: 'ERR_ACCESS_DENIED' });
}
console.log('node ' + ver + ': ' + (modern ? 'config-file grants are inherited by the child' : 'pre-24.23 behaviour confirmed for the command-line form'));
