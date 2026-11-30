"""Run every preset of the time-ordered ID model. Author: Sandeep Belgavi."""
import json
from model import PRESETS, run_preset


def main():
    out = {name: run_preset(name)['metrics'] for name in PRESETS}
    print(json.dumps(out, indent=2))
    return out


if __name__ == '__main__':
    main()
