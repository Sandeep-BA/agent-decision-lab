"""Bucket table for the article. Author: Sandeep Belgavi."""
import json
from buckets import floor_mod, java_string_hash, legacy, mask

KEYS = ["CASE-1001", "polygenelubricants", "GydZG_", "DESIGNING WORKHOUSES"]
RESULT = {k: {"hash": java_string_hash(k), "legacy16": legacy(k, 16), "floormod16": floor_mod(k, 16), "mask16": mask(k, 16),
              "legacy10": legacy(k, 10), "floormod10": floor_mod(k, 10), "mask10": mask(k, 10)} for k in KEYS}

if __name__ == "__main__":
    print(json.dumps(RESULT, indent=2))
