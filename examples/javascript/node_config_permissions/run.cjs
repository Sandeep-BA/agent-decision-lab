// Author: Sandeep Belgavi. Run the probe in the configuration-file and command-line forms with a given Node.js binary.
// Usage: node run.cjs [path-to-node]   (defaults to the node running this script)
'use strict';
const { spawnSync } = require('node:child_process');
const path = require('node:path');
const bin = process.argv[2] || process.execPath;
const here = __dirname;
const forms = {
  config_file_only: ['--config-file=' + path.join(here, 'node.config.json')],
  permission_flag_plus_config: ['--permission', '--config-file=' + path.join(here, 'grants-only.config.json')],
  command_line_only: ['--permission', '--allow-child-process', '--allow-fs-read=*'],
  experimental_flag_plus_config: ['--permission', '--experimental-config-file=' + path.join(here, 'grants-only.config.json')],
};
function clean(text) {
  return text.split(here).join('<example dir>').split(bin).join('node').trim();
}
function runForm(args) {
  const r = spawnSync(bin, [...args, path.join(here, 'parent.cjs')], { encoding: 'utf8' });
  const line = (r.stdout || '').trim().split('\n').find((l) => l.startsWith('{'));
  if (line) return JSON.parse(line);
  const err = (r.stderr || '').split('\n').find((l) => l.trim() && !/Warning|trace-warnings/.test(l)) || 'exit ' + r.status;
  return { error: clean(err) };
}
const out = {};
for (const [name, args] of Object.entries(forms)) out[name] = runForm(args);
module.exports = { runForm, forms, out };
if (require.main === module) console.log(JSON.stringify(out, null, 1));
