"""Token counts and round-trip fidelity for 1, 5, 25 and 100 synthetic order rows. Author: Sandeep Belgavi.

Run: python example.py            (prints JSON; compare with expected.json)
"""
import json

import formats


def main():
    return {'tiktoken_encodings': list(formats.ENCODINGS),
            'rows': {str(n): formats.measure(n) for n in (1, 5, 25, 100)}}


if __name__ == '__main__':
    print(json.dumps(main(), indent=2))
