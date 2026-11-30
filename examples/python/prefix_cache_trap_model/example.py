"""Run every preset of the prefix-cache trap model and print the headline numbers. Author: Sandeep Belgavi."""
import json
from model import PRESETS, run_preset

KEYS = ('completed_sessions', 'follow_up_hit_fraction', 'last_window_hit_fraction', 'sessions_in_system_end',
        'waiting_at_client_end', 'paused_sessions', 'mean_client_wait_s', 'trapped')


def main():
    first = run_preset('steady_no_burst')['metrics']
    out = {'capacities_sessions_per_s': {'all_follow_ups_hit': first['all_hit_capacity_per_s'], 'every_turn_misses': first['all_miss_capacity_per_s']},
           'presets': {}}
    for name in PRESETS:
        r = run_preset(name)
        out['presets'][name] = dict({k: r['metrics'][k] for k in KEYS}, window_hit_fractions=[w['hit_fraction'] for w in r['rows']])
    print(json.dumps(out, indent=2))
    return out


if __name__ == '__main__':
    main()
