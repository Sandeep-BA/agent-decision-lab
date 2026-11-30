"""Three synthetic judges scored against the same 500 reviewer labels (40 failures). Author: Sandeep Belgavi.

Run: python example.py   (prints JSON matching expected.json)
"""
import json
import validate as v

JUDGES = {
    # tp, fn, fp, tn over 40 reviewer failures and 460 passes
    'always_pass': (0, 40, 0, 460),
    'lenient_judge': (14, 26, 4, 456),
    'careful_judge': (34, 6, 14, 446),
}


def main():
    out = {}
    for name, counts in JUDGES.items():
        r = v.report(v.confusion(v.pairs_from_counts(*counts)))
        out[name] = {**r, 'decision': v.decide(r)}
    # How many labelled failures to bound recall near 0.85 to +/- 0.10, and +/- 0.05?
    f10, f05 = v.failures_needed(0.85, 0.10), v.failures_needed(0.85, 0.05)
    out['sample_size'] = {'failures_for_pm_0.10': f10, 'random_cases_at_8pct': v.cases_needed(f10, 0.08),
                          'failures_for_pm_0.05': f05, 'random_cases_at_8pct_for_pm_0.05': v.cases_needed(f05, 0.08)}
    # Enriched calibration: label 120 known failures and 120 passes, then estimate precision at the real 8 percent.
    tp, fn, fp, tn = 102, 18, 4, 116
    recall, fpr = tp / (tp + fn), fp / (fp + tn)
    prev = 0.08
    out['enriched_sample'] = {'labelled_failures': tp + fn, 'labelled_passes': fp + tn, 'recall': round(recall, 3),
                              'recall_95ci': [round(x, 3) for x in v.wilson(tp, tp + fn)], 'false_positive_rate': round(fpr, 4),
                              'precision_at_8pct': round(recall * prev / (recall * prev + fpr * (1 - prev)), 3),
                              'naive_precision_in_enriched_sample': round(tp / (tp + fp), 3)}
    return out


if __name__ == '__main__':
    print(json.dumps(main(), indent=1))
