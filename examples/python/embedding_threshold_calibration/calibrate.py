"""Threshold metrics and cost-based calibration. Author: Sandeep Belgavi."""


def confusion(scores, labels, t):
    tp = sum(1 for s, l in zip(scores, labels) if s >= t and l)
    fp = sum(1 for s, l in zip(scores, labels) if s >= t and not l)
    fn = sum(1 for s, l in zip(scores, labels) if s < t and l)
    precision = tp / (tp + fp) if tp + fp else 1.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    return {"t": t, "matches": tp + fp, "false_matches": fp, "missed": fn, "precision": round(precision, 2), "recall": round(recall, 2)}


def weighted_errors(scores, labels, t, false_match_cost=1.0, miss_cost=1.0):
    c = confusion(scores, labels, t)
    return false_match_cost * c["false_matches"] + miss_cost * c["missed"]


def calibrate(scores, labels, false_match_cost=1.0, miss_cost=1.0):
    return min(sorted(set(scores)), key=lambda t: (weighted_errors(scores, labels, t, false_match_cost, miss_cost), -t))
