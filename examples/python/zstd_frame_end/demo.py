"""Encode boundary lengths both ways and decode them. Author: Sandeep Belgavi."""
import json, os
from toy_encoder import BLOCK, TruncatedSource, decode, encode_end_loop, encode_single_end_then_flush

SIZES = [0, 1, BLOCK - 1, BLOCK, BLOCK + 1, 200_000, 2 * BLOCK, 3 * BLOCK]


def outcome(encoder, data):
    try:
        return "decodes" if decode(encoder(data)) == data else "mismatch"
    except TruncatedSource as e:
        return str(e)


RESULTS = []
for size in SIZES:
    data = os.urandom(size)
    RESULTS.append({"bytes": size, "single_end_then_flush": outcome(encode_single_end_then_flush, data), "end_loop": outcome(encode_end_loop, data)})

if __name__ == "__main__":
    print(json.dumps(RESULTS, indent=2))
