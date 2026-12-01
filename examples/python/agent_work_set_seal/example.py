"""Print every preset of the completion model and pin them in expected.json. Author: Sandeep Belgavi."""
import json

import model


def build():
    return {name: model.run_preset(name)['metrics'] for name in model.PRESETS}


if __name__ == '__main__':
    out = build()
    for k, v in out.items():
        print(f"{k:32} {v['verdict']:38} declared {v['declared_complete_ms']} ms, last item {v['true_done_ms']} ms, {v['items_after_declaration']} after")
    with open('expected.json', 'w', encoding='utf-8', newline='\n') as f:
        json.dump(out, f, indent=1)
        f.write('\n')
