# ip_range_cidr

**Author: Sandeep Belgavi**

Companion to the guide *An IP Range Is Rarely One CIDR Block* on aicassindra.com
(https://aicassindra.com/blogs/networking/ip_range_to_cidr_blocks.html).

`ranges.py` turns a first and a last IPv4 address into CIDR blocks in four ways and counts the addresses that are too many or missing. The tests compare the exact method with the Python standard library.

All data is synthetic. No secrets are needed; `.env.example` holds no credentials.

Files: ranges.py, vectors.json, test_ranges.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer, standard library only.

## Run

```
python ranges.py
python -m unittest -v
python ranges.py --vectors > vectors.json
```

## Expected output

`expected_output.txt`: the range 192.0.2.10 to 192.0.2.50 needs six blocks; of all 32,896 ranges inside one /24, 511 are a single block.

## Tests

Seven tests: 2,006 ranges against `ipaddress.summarize_address_range`, two wrong methods, host bits, both kinds of range end, IPv6, and vectors with invalid input.

## Limitations

- The own code covers IPv4; IPv6 is tested with the standard library only.
- Counts over a grid of ranges, not rates of real rule sets.
- No firewall is configured.
