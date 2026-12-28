# ajv_prototype_keys

**Author: Sandeep Belgavi**

Companion to the guide *Ajv 8.21 Rejects Extra Keys Named toString That 8.20 Accepted* on aicassindra.com
(https://aicassindra.com/blogs/security/ajv_8_21_prototype_named_properties.html).

`probe.cjs` compiles five object schemas that forbid extra keys and sends six extra keys to each, among them `toString` and `__proto__`. It also checks `uniqueItems` and what a template string does with an accepted object.

All data is synthetic. No secrets are needed; `.env.example` holds no credentials.

Files: probe.cjs, test.cjs, package.json, measured_8.20.0.json, measured_8.20.0_fde_3.1.3.json, measured_8.21.0.json, .env.example.

## Prerequisites

Node.js 20 or newer (recorded with 22.17.0) and ajv 8.21.0. For the comparison, a second folder with `npm install ajv@8.20.0`.

## Run

```
node test.cjs
npm install
node probe.cjs .
```

## Expected output

The recorded files: with 8.20.0 two of the five schemas accept the names of built-in object members and reject `approved`; with 8.21.0 all five reject all six.

## Tests

`test.cjs` reads the recorded runs and checks the schemas, the unique arrays and the error in the template string.

## Limitations

- Draft 2020-12 build with strict mode off; other drafts and generated standalone code were not tested.
- The schemas are small examples; the names are a selection.
- A rejected key says nothing about values in accepted keys.
