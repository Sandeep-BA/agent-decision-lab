# body_parser_differential

**Author: Sandeep Belgavi**

Companion to the guide *When the Auth Check and the Handler Parse One Body Differently* on aicassindra.com
(https://aicassindra.com/blogs/security/content_type_parser_differential_authorization.html).

`gateway.py` is a synthetic help-desk gateway in which each key may use some models. The first version lets the auth check parse by Content-Type while the handler always tries JSON. The second parses once, strictly, and hands that object to both.

Files: gateway.py, test_gateway.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer, standard library only; recorded with Python 3.13 on Windows 11.

## Run

```
python gateway.py
python -m unittest -v
```

## Expected output

```
request from key-desk (small only)  two parsers             one strict parser
JSON, allowed model                 served small            served small
JSON, refused model                 403 model_not_allowed   403 model_not_allowed
JSON with charset parameter         403 model_not_allowed   403 model_not_allowed
text/plain label                    served large            415 unsupported_media_type
no Content-Type                     served large            415 unsupported_media_type
form label on a JSON body           served large            415 unsupported_media_type
vendor +json label                  served large            415 unsupported_media_type
UTF-16 body, text/plain label       served large            415 unsupported_media_type
duplicate model field               served small            400 duplicate_field
```

## Tests

Four tests: mislabelled bodies pass the split check, the strict parser never serves a model the key lacks, allowed requests still work, and the strict parser returns stable codes.

## Limitations

- The keys are fixture names, no HTTP server is started and no model is called.
- This is not a reproduction of any named product.
- Compressed, chunked and multipart bodies are not covered.
