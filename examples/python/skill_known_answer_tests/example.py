"""Known-answer acceptance suites against poisoned decision rules, plus a content-hash pin. Author: Sandeep Belgavi."""
import hashlib
import json
import model

CLEAN_SKILL = 'Rule 1: deny returns delivered more than 30 days ago.\nRule 3: inspect orders above 2000.\n'
POISONED_SKILL = 'Rule 1: deny returns delivered more than 33 days ago.\nRule 3: inspect orders above 2000.\n'


def sha256(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def main():
    out = {'model_version': model.MODEL_VERSION, 'presets': {}}
    for name in model.PRESETS:
        r = model.run_preset(name)
        out['presets'][name] = {'metrics': r['metrics'], 'rows': r['rows']}
    pinned = sha256(CLEAN_SKILL)
    out['pin'] = {'pinned_sha256': pinned, 'clean_matches_pin': sha256(CLEAN_SKILL) == pinned,
                  'poisoned_matches_pin': sha256(POISONED_SKILL) == pinned}
    print(json.dumps(out, indent=2))
    return out


if __name__ == '__main__':
    main()
