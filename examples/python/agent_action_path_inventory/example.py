"""Classify each channel of the synthetic refund agent without and with an egress filter. Author: Sandeep Belgavi."""
import json

import inventory

if __name__ == '__main__':
    print(json.dumps([inventory.run(False), inventory.run(True)], indent=2))
