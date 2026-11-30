"""Export one tool-call span with a naive and a masking serializer and report what leaked. Author: Sandeep Belgavi."""
import json

import masking

if __name__ == '__main__':
    print(json.dumps(masking.run(), indent=2))
