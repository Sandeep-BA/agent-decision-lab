"""Run five metamorphic relations against a clean extractor and four planted flaws. Author: Sandeep Belgavi."""
import json
import metamorphic as m


def main():
    out = {'source_cases': len(m.source_cases()), 'results': {}}
    for flaws in [()] + [(f,) for f in m.FLAWS]:
        r = m.run_relations(flaws)
        out['results'][flaws[0] if flaws else 'clean'] = {rel: [v['checks'], v['violations'], v['first']] for rel, v in r.items()}
    print(json.dumps(out, indent=2))
    return out


if __name__ == '__main__':
    main()
