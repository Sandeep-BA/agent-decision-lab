"""Print every preset of the lab model with its verdict and key metrics. Author: Sandeep Belgavi."""
import json
import model

if __name__ == '__main__':
    print(json.dumps({name: model.run_preset(name)['metrics'] for name in model.PRESETS}, indent=2))
