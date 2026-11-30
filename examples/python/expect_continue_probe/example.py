"""Print what each local server answers to upload headers carrying Expect: 100-continue (pinned in expected.json).
Author: Sandeep Belgavi. No curl needed; run probe_curl.py for the timed curl measurements."""
import json

from raw_client import interim_answers

if __name__ == '__main__':
    print(json.dumps(interim_answers(), indent=1))
