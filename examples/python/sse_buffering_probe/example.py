"""Run the five relay modes and print when events arrived. Author: Sandeep Belgavi."""
import json
import platform
import sys
import probe

if __name__ == '__main__':
    n, interval = 20, 0.1
    out = {'python': sys.version.split()[0], 'os': platform.system(), 'events': n, 'interval_s': interval, 'buffer_threshold_bytes': 4096,
           'results': [probe.measure(m, n, interval) for m in probe.MODES]}
    print(json.dumps(out, indent=2))
