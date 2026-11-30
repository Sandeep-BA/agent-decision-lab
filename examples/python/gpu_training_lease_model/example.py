"""Print the metrics of every preset of the GPU lease admission model (pinned in expected.json). Author: Sandeep Belgavi."""
import json

import model


def build():
    return {name: model.run_preset(name)['metrics'] for name in model.PRESETS}


if __name__ == '__main__':
    print(json.dumps(build(), indent=1))
