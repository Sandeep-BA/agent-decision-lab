"""Compare closing regression tasks at merge with closing them on measured recovery. Author: Sandeep Belgavi."""
import json

import model


def main():
    out = {name: model.run_preset(name)['metrics'] for name in model.PRESETS}
    out['measured_trace_first_6'] = model.run_preset('measured')['trace'][:6]
    out['close_on_merge_still_regressed'] = [
        {k: x[k] for k in ('task', 'regression_pct', 'fix', 'true_recovery_pct')}
        for x in model.run_preset('close_on_merge')['rows'] if x['closed_while_regressed']][:5]
    return out


if __name__ == '__main__':
    print(json.dumps(main(), indent=2))
