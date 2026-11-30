"""Check five synthetic runs at step boundaries and classify how each ended. Author: Sandeep Belgavi."""
import json
import checks


def main():
    results = [checks.check_run(r) for r in checks.RUNS]
    out = {'results': results, 'summary': checks.summarize(results)}
    print(json.dumps(out, indent=2))
    return out


if __name__ == '__main__':
    main()
