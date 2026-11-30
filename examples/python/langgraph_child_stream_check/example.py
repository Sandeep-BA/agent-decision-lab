"""Print every preset of the stream routing model as JSON (pinned in expected.json). Author: Sandeep Belgavi."""
import json

import model


def build():
    return {name: {'metrics': model.run_preset(name)['metrics'], 'problems': model.run_preset(name)['problems']} for name in model.PRESETS}


if __name__ == '__main__':
    print(json.dumps(build(), indent=1))
