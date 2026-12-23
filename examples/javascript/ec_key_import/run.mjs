// Print the probe as JSON. Author: Sandeep Belgavi. Usage: node run.mjs  or  deno run run.mjs
import { probe } from './ec_keys.mjs';
console.log(JSON.stringify(await probe(), null, 1));
