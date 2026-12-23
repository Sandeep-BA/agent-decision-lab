// Print every scenario as JSON. Author: Sandeep Belgavi. Usage: node run.mjs  or  deno run --allow-net run.mjs
import { all } from './pipelined.mjs';
console.log(JSON.stringify(await all(), null, 1));
// The emit-close scenario leaves a handle open on Node.js, so exit explicitly.
if (typeof Deno === 'undefined') process.exit(0);
