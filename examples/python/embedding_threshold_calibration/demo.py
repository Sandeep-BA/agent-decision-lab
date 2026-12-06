"""Recompute the article tables from recorded scores. Author: Sandeep Belgavi."""
import json
from pathlib import Path
from calibrate import calibrate, confusion, weighted_errors
from pairs import LABELS

SCORES = json.loads((Path(__file__).parent / "recorded-scores.json").read_text(encoding="utf-8"))["scores"]
N, M = SCORES["nomic-embed-text"], SCORES["all-minilm"]
RESULT = {
    "ranges": {k: {"same": [min(v[:12]), max(v[:12])], "different": [min(v[12:]), max(v[12:])]} for k, v in SCORES.items()},
    "minilm_threshold_on_nomic": confusion(N, LABELS, 0.6345),
    "nomic_threshold_on_minilm": confusion(M, LABELS, 0.8516),
    "nomic_calibrated": calibrate(N, LABELS),
    "nomic_cost3": {t: weighted_errors(N, LABELS, t, 3.0, 1.0) for t in (0.8516, 0.8931)},
    "minilm_calibrated": calibrate(M, LABELS),
}

if __name__ == "__main__":
    print(json.dumps(RESULT, indent=2))
