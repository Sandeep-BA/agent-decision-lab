"""Report milliseconds per point and pick a checkpoint on fresh questions. Author: Sandeep Belgavi."""
import json

from latency import SYSTEMS, best_within, build_history, choose, frontier, steps


def main():
    f = frontier(SYSTEMS)
    history = build_history()
    return {
        'pareto_frontier': f,
        'off_frontier': sorted(set(SYSTEMS) - set(f)),
        'frontier_steps': steps(SYSTEMS, f),
        'best_within_budget': {f'{b:.2f}s': best_within(SYSTEMS, b) for b in (0.40, 0.60, 1.00, 1.50)},
        'build_history': history,
        'checkpoint_choice': choose(history),
    }


if __name__ == '__main__':
    print(json.dumps(main(), indent=2))
