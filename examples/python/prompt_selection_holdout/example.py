"""Twenty prompt variants, one eval set: the reported winner's score versus a held-out split. Author: Sandeep Belgavi."""
import json, math
from holdout import experiment, expected_max_normal, held_out_size, reuse_holdout, wilson


def main():
    equal = [0.70] * 20
    one_better = [0.70] * 19 + [0.75]
    sd = math.sqrt(0.7 * 0.3 / 100)
    out = {
        'twenty_equal_variants': experiment(equal),
        'predicted_bias_from_order_statistics': round(expected_max_normal(20) * sd, 4),
        'expected_max_of_20_standard_normals': expected_max_normal(20),
        'one_variant_truly_better': experiment(one_better),
        'one_better_with_400_tuning_cases': experiment(one_better, n_tune=400, trials=1000),
        'held_out_cases_for_half_width': {'0.05': held_out_size(0.05), '0.03': held_out_size(0.03)},
        'wilson_interval_210_of_300': wilson(210, 300),
        'held_out_reused_for_10_rounds_of_20_variants': reuse_holdout(equal, rounds=10, trials=300),
    }
    print(json.dumps(out, indent=2))
    return out


if __name__ == '__main__':
    main()
