# fail_fast_lists

**Author: Sandeep Belgavi**

Companion to the guide *One Bad List Can Produce a Hundred Thousand Validation Errors* on aicassindra.com
(https://aicassindra.com/blogs/security/mcp_1_30_1_fail_fast_list_validation.html).

`list_errors.py` validates lists of bad order ids with four Pydantic models, with and without `fail_fast` and `max_length`, and measures the number of errors, the message size and the time. It then calls a FastMCP tool of the installed mcp version with the same lists.

Files: list_errors.py, test_list_errors.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer; recorded with Python 3.13 on Windows 11, pydantic 2.14.4 and mcp 1.30.0 and 1.30.1, each in its own virtual environment. mcp 1.30.1 was not on PyPI on 2026-12-22 when this was recorded, so `requirements.txt` pins the commit of the v1.30.1 tag.

## Run

On Linux or macOS, use `.venv-new/bin/python` in place of `.venv-new/Scripts/python`.

```
python -m venv .venv-new && .venv-new/Scripts/python -m pip install -r requirements.txt
.venv-new/Scripts/python list_errors.py
.venv-new/Scripts/python -m unittest -v
python -m venv .venv-old && .venv-old/Scripts/python -m pip install mcp==1.30.0 pydantic==2.14.4
.venv-old/Scripts/python list_errors.py
```

## Expected output

```
pydantic 2.14.4 mcp 1.30.0
10 bad items, request 65 bytes
  AllErrors  {'errors': 10, 'message_bytes': 2204, 'ms': 0.1}
  FirstError {'errors': 1, 'message_bytes': 250, 'ms': 0.0}
  LengthOnly {'errors': 10, 'message_bytes': 2205, 'ms': 0.0}
  Bounded    {'errors': 1, 'message_bytes': 247, 'ms': 0.0}
1000 bad items, request 5015 bytes
  AllErrors  {'errors': 1000, 'message_bytes': 218926, 'ms': 2.3}
  FirstError {'errors': 1, 'message_bytes': 250, 'ms': 0.0}
  LengthOnly {'errors': 1000, 'message_bytes': 218927, 'ms': 2.4}
  Bounded    {'errors': 1, 'message_bytes': 247, 'ms': 0.1}
100000 bad items, request 500015 bytes
  AllErrors  {'errors': 100000, 'message_bytes': 22088928, 'ms': 271.6}
  FirstError {'errors': 1, 'message_bytes': 250, 'ms': 10.4}
  LengthOnly {'errors': 1, 'message_bytes': 287, 'ms': 61.5}
  Bounded    {'errors': 1, 'message_bytes': 247, 'ms': 11.6}
100000 items, only the last is bad: {'AllErrors': {'errors': 1, 'message_bytes': 253, 'ms': 21.4}, 'FirstError': {'errors': 1, 'message_bytes': 254, 'ms': 18.9}, 'Bounded': {'errors': 1, 'message_bytes': 284, 'ms': 76.9}}
100000 good items: {'AllErrors': {'errors': 0, 'message_bytes': 0, 'ms': 36.5}, 'FirstError': {'errors': 0, 'message_bytes': 0, 'ms': 22.6}, 'Bounded': {'errors': 1, 'message_bytes': 284, 'ms': 53.7}}
FastMCP tool 10 {'chars': 2251, 'ms': 355.9, 'start': 'Error executing tool label_orders: 10 validation errors for label_ordersArguments / order_ids.0 /   Input should be a valid integer, unable to parse string as an in'}
FastMCP tool 1000 {'chars': 218973, 'ms': 8.0, 'start': 'Error executing tool label_orders: 1000 validation errors for label_ordersArguments / order_ids.0 /   Input should be a valid integer, unable to parse string as an '}
FastMCP tool 100000 {'chars': 22088975, 'ms': 724.2, 'start': 'Error executing tool label_orders: 100000 validation errors for label_ordersArguments / order_ids.0 /   Input should be a valid integer, unable to parse string as a'}

pydantic 2.14.4 mcp 1.30.1
10 bad items, request 65 bytes
  AllErrors  {'errors': 10, 'message_bytes': 2204, 'ms': 0.2}
  FirstError {'errors': 1, 'message_bytes': 250, 'ms': 0.0}
  LengthOnly {'errors': 10, 'message_bytes': 2205, 'ms': 0.1}
  Bounded    {'errors': 1, 'message_bytes': 247, 'ms': 0.0}
1000 bad items, request 5015 bytes
  AllErrors  {'errors': 1000, 'message_bytes': 218926, 'ms': 7.0}
  FirstError {'errors': 1, 'message_bytes': 250, 'ms': 0.1}
  LengthOnly {'errors': 1000, 'message_bytes': 218927, 'ms': 6.4}
  Bounded    {'errors': 1, 'message_bytes': 247, 'ms': 0.3}
100000 bad items, request 500015 bytes
  AllErrors  {'errors': 100000, 'message_bytes': 22088928, 'ms': 736.0}
  FirstError {'errors': 1, 'message_bytes': 250, 'ms': 13.2}
  LengthOnly {'errors': 1, 'message_bytes': 287, 'ms': 64.1}
  Bounded    {'errors': 1, 'message_bytes': 247, 'ms': 12.2}
100000 items, only the last is bad: {'AllErrors': {'errors': 1, 'message_bytes': 253, 'ms': 19.2}, 'FirstError': {'errors': 1, 'message_bytes': 254, 'ms': 20.7}, 'Bounded': {'errors': 1, 'message_bytes': 284, 'ms': 49.1}}
100000 good items: {'AllErrors': {'errors': 0, 'message_bytes': 0, 'ms': 23.1}, 'FirstError': {'errors': 0, 'message_bytes': 0, 'ms': 24.0}, 'Bounded': {'errors': 1, 'message_bytes': 284, 'ms': 51.7}}
FastMCP tool 10 {'chars': 296, 'ms': 1.2, 'start': 'Error executing tool label_orders: 1 validation error for label_ordersArguments / order_ids.0 /   Input should be a valid integer, unable to parse string as an inte'}
FastMCP tool 1000 {'chars': 296, 'ms': 0.2, 'start': 'Error executing tool label_orders: 1 validation error for label_ordersArguments / order_ids.0 /   Input should be a valid integer, unable to parse string as an inte'}
FastMCP tool 100000 {'chars': 296, 'ms': 1.5, 'start': 'Error executing tool label_orders: 1 validation error for label_ordersArguments / order_ids.0 /   Input should be a valid integer, unable to parse string as an inte'}
```

## Tests

Five tests: a plain list reports every item, fail_fast reports one, a length limit alone still multiplies below the limit, good input passes, and the growth of the tool error in the installed mcp version.

## Limitations

- Times come from one Windows laptop; the counts and sizes repeat.
- The tool is called in process, without a transport.
- One field type.
