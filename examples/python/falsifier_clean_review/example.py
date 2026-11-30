"""Run the five submissions through the falsifier and print what reaches review. Author: Sandeep Belgavi."""
import json

import pipeline

if __name__ == '__main__':
    print(json.dumps(pipeline.run(), indent=2))
