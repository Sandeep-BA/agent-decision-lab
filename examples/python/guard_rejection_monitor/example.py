"""Per-rule control limits catch a model change that the overall rejection rate hides. Author: Sandeep Belgavi."""
import json
from monitor import simulate, p_chart, signals, compare_versions, false_alarm_rate, days_to_detect


def main():
    d = simulate()
    ch = p_chart(d, range(1, 15))
    small = p_chart(simulate(small_days=(16, 17, 18)), range(1, 15))
    out = {
        'baseline_pbar': {r: v['pbar'] for r, v in ch.items()},
        'signals_after_change': {r: v for r, v in signals(ch, 15).items()},
        'signals_before_change': {r: v for r, v in signals(ch).items() if any(day < 15 for day, _ in v)},
        'days_to_first_signal': {r: days_to_detect(ch, r, 15) for r in ch},
        'version_comparison': compare_versions(d, 'model-a', 'model-b'),
        'small_sample_days': {'limits_day_16_n40': [small['refund_over_limit']['points'][15][k] for k in ('n', 'p', 'lcl', 'ucl', 'signal')],
                              'limits_day_19_n400': [small['refund_over_limit']['points'][18][k] for k in ('n', 'p', 'lcl', 'ucl', 'signal')]},
        'false_alarms_without_change': false_alarm_rate(),
    }
    print(json.dumps(out, indent=2))
    return out


if __name__ == '__main__':
    main()
