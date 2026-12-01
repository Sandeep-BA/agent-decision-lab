"""Write the synthetic fixture fixtures/helpdesk.evalset_result.json. Author: Sandeep Belgavi.

A help-desk agent eval set for Belgavi's Book Store, five cases, each run several times. The summaries are what a
saved file can contain; three are deliberately wrong in the ways the audit looks for (see README).
Shapes follow google/adk-python commit 287c0b0e65, snake_case as model_dump_json() writes them; only the fields the audit reads are filled in.
"""
import json
import os

P, F, N = 1, 2, 3


def metric(name, score, status, threshold=0.8):
    return {'metric_name': name, 'threshold': threshold, 'score': score, 'eval_status': status}


def run(case, i, status, metrics, per_invocation=True, rep=True, session=None):
    r = {'eval_set_id': 'helpdesk', 'eval_id': case, 'final_eval_status': status,
         'overall_eval_metric_results': metrics,
         'eval_metric_result_per_invocation': ([{'actual_invocation': {'invocation_id': f'{case}-{i}-1'},
                                             'eval_metric_results': metrics}] if per_invocation and metrics else []),
         'session_id': session or f'sess-{case}-{i}', 'user_id': 'eval-user'}
    if rep:
        r['repetition_index'] = i
    return r


def ok(score=0.9):
    return [metric('final_response_match_v2', score, P), metric('tool_trajectory_avg_score', 1.0, P)]


def bad():
    return [metric('final_response_match_v2', 0.4, F), metric('tool_trajectory_avg_score', 1.0, P)]


def judge_missing():
    return [metric('final_response_match_v2', 0.9, P), metric('rubric_based_final_response_quality_v1', None, N)]


def summary(case, status, n, p, f, c=0, ne=0, max_crashed=0):
    return {'eval_set_id': 'helpdesk', 'eval_id': case, 'final_eval_status': status, 'num_runs': n, 'passed_runs': p,
            'failed_runs': f, 'crashed_runs': c, 'not_evaluated_runs': ne,
            'pass_rate': (p / (p + f)) if p + f else None, 'max_crashed_runs': max_crashed}


runs = []
# CASE-5101 refund policy question: 5 runs, 4 pass, 1 fails. Summary correct.
runs += [run('refund_policy', i, P, ok()) for i in range(4)] + [run('refund_policy', 4, F, bad())]
# CASE-5102 return window: one run had the rubric judge time out (NOT_EVALUATED) while finalEvalStatus says PASSED.
runs += [run('return_window', i, P, ok()) for i in range(3)] + [run('return_window', 3, P, judge_missing()), run('return_window', 4, F, bad())]
# CASE-5103 gift card balance: results of a re-run appended to the file, so indices 1 and 2 appear twice.
runs += [run('gift_card', i, P, ok()) for i in range(5)] + [run('gift_card', 1, F, bad(), session='sess-gift_card-r1'), run('gift_card', 2, P, ok(), session='sess-gift_card-r2')]
# CASE-5104 order status: two runs crashed (FAILED, no metric results); the config allowed one.
runs += [run('order_status', 0, P, ok()), run('order_status', 1, P, ok()), run('order_status', 2, F, []), run('order_status', 3, F, [])]
# CASE-5105 shipping address change: four runs, no summary saved (file written by an older tool).
runs += [run('address_change', i, P, ok(), rep=False) for i in range(4)]

summaries = [
    summary('refund_policy', P, 5, 4, 1),
    summary('return_window', P, 5, 4, 1),                  # counted finalEvalStatus: the judge-missing run as passed
    summary('gift_card', P, 5, 5, 0),                      # summary from the first run only
    summary('order_status', P, 4, 2, 0, c=2, max_crashed=1),
]
result = {'eval_set_result_id': 'helpdesk_agent_helpdesk_1794787200.0', 'eval_set_result_name': 'helpdesk_agent_helpdesk_1794787200_0', 'eval_set_id': 'helpdesk',
          'eval_case_results': runs, 'multi_run_case_summaries': summaries, 'creation_timestamp': 1794787200.0}

if __name__ == '__main__':
    os.makedirs('fixtures', exist_ok=True)
    with open('fixtures/helpdesk.evalset_result.json', 'w', encoding='utf-8', newline='\n') as f:
        json.dump(result, f, indent=1)
        f.write('\n')
    print('wrote fixtures/helpdesk.evalset_result.json', len(runs), 'runs', len(summaries), 'summaries')
