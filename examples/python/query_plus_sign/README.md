# query_plus_sign

**Author: Sandeep Belgavi**

Companion to the guide *Plus Signs in Query Strings: Why a Time Offset Becomes a Space* on aicassindra.com
(https://aicassindra.com/blogs/networking/query_string_plus_sign_space.html).

`plus.py` sends five texts through three ways to write a query value, five gateways and two ways to read it. The folder `clients` prints what the standard functions of JavaScript and Java do with the same texts.

All data is synthetic. No secrets are needed; `.env.example` holds no credentials.

Files: plus.py, clients/encode.mjs, clients/Encode.java, clients/expected_js.txt, clients/expected_java.txt, vectors.json, test_plus.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer. For the clients: Node.js 20 or newer and JDK 17 or newer (recorded with 22.17.0 and 23.0.2).

## Run

```
python plus.py
python -m unittest -v
node clients/encode.mjs
java clients/Encode.java
python plus.py --vectors > vectors.json
```

## Expected output

`expected_output.txt`: the pasted time loses its plus with a form reader, percent-encoded values survive both readers, and 46 of 150 settings change the text.

## Tests

Seven tests: the time offset, form and percent writers, gateways, the standard library, counts with `vectors.json`, and invalid settings.

## Limitations

- One parameter with ASCII texts; repeated parameters, paths and other character sets are not covered.
- The gateways are generic patterns, not products.
- 46 of 150 is a count of this grid, not a rate.
