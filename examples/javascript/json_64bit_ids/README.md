# json_64bit_ids

**Author: Sandeep Belgavi**

Companion to the guide *A 64-Bit ID Changes After JSON.parse in JavaScript* on aicassindra.com
(https://aicassindra.com/blogs/networking/json_64bit_ids_javascript_precision.html).

`ids.mjs` parses five synthetic order ids three ways: plain `JSON.parse`, a reviver that reads the source text into a BigInt, and a strict parse that refuses unsafe integers. It also counts how many of 1000 consecutive ids survive near 2^53, 2^60 and 2^63.

Files: ids.mjs, ids.check.mjs, expected_output.txt, .env.example.

## Prerequisites

Node.js 21 or newer for the source text repair (recorded with Node.js 22.17.0 on Windows 11); no packages.

## Run

```
node ids.mjs
node --test ids.check.mjs
```

## Expected output

```
node v22.17.0, reviver source text: yes
sent                  naive JSON.parse      reviver with source
9007199254740991      9007199254740991      9007199254740991
9007199254740993      9007199254740992      9007199254740993   <- changed
1328467534893056001   1328467534893056000   1328467534893056001   <- changed
1328467534893056002   1328467534893056000   1328467534893056002   <- changed
42                    42                    42
strict parse: unsafe integer in field(s): id
1000 consecutive ids from 2^53: 501 distinct doubles, 499 ids lost, spacing 2
1000 consecutive ids from 2^60: 5 distinct doubles, 995 ids lost, spacing 256
1000 consecutive ids from 2^63: 1 distinct doubles, 999 ids lost, spacing 2048
```

## Tests

Seven tests: the rounding of three ids, two orders collapsing into one key, the reviver repair, the strict parse, the spacing of doubles, the collision counts, and the support check.

## Limitations

- Node.js only; browsers use the same number type, but support for the source text argument depends on the engine version.
- Integers only; large decimals have their own rounding.
- The ids are synthetic.
