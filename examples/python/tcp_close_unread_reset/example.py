"""Run each close mode with no body and with a 4,000,000-byte body, 10 trials each. Author: Sandeep Belgavi.
The 1,000-byte case is a race (the server may read the whole body with the header), so it is not printed."""
import json

import probe

if __name__ == '__main__':
    rows = [probe.stable(probe.summary(mode, size, trials=10)) for mode in probe.MODES for size in (0, 4_000_000)]
    print(json.dumps(rows, indent=2))
