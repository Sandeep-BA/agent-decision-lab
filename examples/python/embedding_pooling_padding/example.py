"""Print every preset of the pooling model and pin them in expected.json. Author: Sandeep Belgavi."""
import json

import model


def build():
    return {name: model.run_preset(name)['metrics'] for name in model.PRESETS}


if __name__ == '__main__':
    out = build()
    for k, m in out.items():
        print(f"{k:30} pads {m['pad_positions']:2}  cosine(alone, batch) {m['cosine_alone_vs_batch']:9}  top alone {m['top_document_alone']:10} top in batch {m['top_document_in_batch']}")
    with open('expected.json', 'w', encoding='utf-8', newline='\n') as f:
        json.dump(out, f, indent=1)
        f.write('\n')
