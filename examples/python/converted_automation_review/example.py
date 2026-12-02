"""Review the synthetic conversion report. Author: Sandeep Belgavi.

Run: python example.py            (prints JSON; compare with expected.json)
"""
import json

import review


def main():
    return review.review(review.load('conversion_report.json'), review.load('old_inventory.json'))


if __name__ == '__main__':
    print(json.dumps(main(), indent=2))
