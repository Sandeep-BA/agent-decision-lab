"""End-state checks pass six refund decisions; a route check rejects three. Author: Sandeep Belgavi."""
import json
import route


def main():
    out = route.audit(route.DECISIONS)
    out['expected'] = {c: route.expected(c) for c in sorted(route.CASES)}
    print(json.dumps(out, indent=2))
    return out


if __name__ == '__main__':
    main()
