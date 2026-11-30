"""Six Windows paths, four containment checks, fail-open versus fail-closed ignore filtering. Author: Sandeep Belgavi."""
import json
import containment as c


def main():
    inside = [dict({'case': label}, **{k: f(path, c.ROOT) for k, f in c.CHECKS.items()}) for label, path in c.PATHS]
    out = {'root': c.ROOT, 'rules': c.RULES, 'inside': inside, 'fail_open': c.table('fail_open'), 'fail_closed': c.table('fail_closed')}
    print(json.dumps(out, indent=2))
    return out


if __name__ == '__main__':
    main()
