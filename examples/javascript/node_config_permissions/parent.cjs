// Author: Sandeep Belgavi. Synthetic probe: does a child Node.js process inherit the parent's permission grants?
'use strict';
const { spawnSync } = require('node:child_process');
const path = require('node:path');
const os = require('node:os');
const target = path.join(os.tmpdir(), 'node-config-permissions-probe.txt');
const childCode = `
const fs = require('fs');
let wrote = false, err = null;
try { fs.writeFileSync(${JSON.stringify(target)}, 'x'); wrote = true; } catch (e) { err = e.code || String(e); }
const has = (s) => process.permission ? process.permission.has(s) : null;
console.log(JSON.stringify({ permission: typeof process.permission === 'object', read: has('fs.read'), write: has('fs.write'), spawn: has('child'), wrote, err }));
`;
let parentWrite;
try { require('node:fs').writeFileSync(target, 'x'); parentWrite = 'allowed'; } catch (e) { parentWrite = e.code; }
const r = spawnSync(process.execPath, ['-e', childCode]);
console.log(JSON.stringify({ node: process.version, parentPermission: typeof process.permission === 'object', parentWrite,
  child: JSON.parse(r.stdout.toString().trim() || 'null') }));
