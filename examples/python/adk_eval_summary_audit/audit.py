"""Audit persisted multi-run summaries in an ADK .evalset_result.json against the per-run records. Author: Sandeep Belgavi.

Field names and counting rules follow google/adk-python at commit 287c0b0e65 (14 November 2026, main branch):
EvalSetResult.eval_case_results (one EvalCaseResult per run, with repetition_index) and
EvalSetResult.multi_run_case_summaries (one MultiRunCaseSummary per eval case). The local results manager writes
.adk/eval_history/<name>.evalset_result.json with model_dump_json(), so keys on disk are snake_case; the models also
accept camelCase aliases, and older files were double-encoded (a JSON string holding the JSON). load() accepts all three.
EvalStatus values: 1 PASSED, 2 FAILED, 3 NOT_EVALUATED, 4 INFORMATIONAL.

Run status, as in _eval_case_result_multi_run_aggregator.get_run_status:
  crashed      finalEvalStatus FAILED with no overall metric results and no per-invocation metric results
  failed       finalEvalStatus FAILED otherwise
  undecided    any overall metric NOT_EVALUATED, or no metric gated the run
  passed       finalEvalStatus PASSED otherwise
passRate = passed / (passed + failed), None when no run was decided.
This is an independent re-implementation for auditing saved files; it does not import ADK.
"""
from __future__ import annotations

import json
import re
from collections import defaultdict

PASSED, FAILED, NOT_EVALUATED = 1, 2, 3


def crashed(run: dict) -> bool:
    return (run.get('final_eval_status') == FAILED and not run.get('overall_eval_metric_results')
            and not any(inv.get('eval_metric_results') for inv in run.get('eval_metric_result_per_invocation') or []))


def run_status(run: dict) -> str:
    if crashed(run):
        return 'crashed'
    if run.get('final_eval_status') == FAILED:
        return 'failed'
    if any(m.get('eval_status') == NOT_EVALUATED for m in run.get('overall_eval_metric_results') or []):
        return 'undecided'
    if run.get('final_eval_status') == PASSED:
        return 'passed'
    return 'undecided'


def recompute(runs: list[dict]) -> dict:
    st = [run_status(r) for r in runs]
    passed, failed, crash = st.count('passed'), st.count('failed'), st.count('crashed')
    decided = passed + failed
    return {'num_runs': len(runs), 'passed_runs': passed, 'failed_runs': failed, 'crashed_runs': crash,
            'not_evaluated_runs': len(runs) - decided - crash, 'pass_rate': passed / decided if decided else None}


def audit(result: dict) -> dict:
    by_case = defaultdict(list)
    for r in result.get('eval_case_results', []):
        by_case[r.get('eval_id', '')].append(r)
    summaries = {s.get('eval_id', ''): s for s in result.get('multi_run_case_summaries') or []}
    findings = []

    def flag(case, kind, detail):
        findings.append({'eval_id': case, 'kind': kind, 'detail': detail})

    for r in result.get('eval_case_results', []):
        if r.get('eval_set_id') != result.get('eval_set_id'):
            flag(r.get('eval_id'), 'eval_set_mismatch', f"run eval_set_id {r.get('eval_set_id')!r} in a result for {result.get('eval_set_id')!r}")
    for case, runs in sorted(by_case.items()):
        idx = [r.get('repetition_index') for r in runs]
        known = [i for i in idx if i is not None]
        if len(known) < len(idx):
            flag(case, 'missing_repetition_index', f'{len(idx) - len(known)} of {len(idx)} runs have no repetition_index')
        dup = sorted({i for i in known if known.count(i) > 1})
        if dup:
            flag(case, 'duplicate_repetition_index', f'indices {dup} appear more than once; results from two runs were combined')
        if known and sorted(set(known)) != list(range(len(set(known)))):
            flag(case, 'repetition_gap', f'indices {sorted(set(known))} are not 0..{len(set(known)) - 1}')
        sessions = [r.get('session_id') for r in runs]
        if len(set(sessions)) < len(sessions):
            flag(case, 'duplicate_session', 'two runs share a sessionId')
        s = summaries.get(case)
        if s is None:
            if len(runs) > 1:
                flag(case, 'missing_summary', f'{len(runs)} runs but no multi_run_case_summaries entry')
            continue
        want = recompute(runs)
        for k, v in want.items():
            got = s.get(k)
            same = (got is None and v is None) or (got is not None and v is not None and abs(got - v) < 1e-9)
            if not same:
                flag(case, 'count_mismatch', f'{k}: saved {got}, recomputed {v}')
        if want['crashed_runs'] > s.get('max_crashed_runs', 0) and s.get('final_eval_status') != FAILED:
            flag(case, 'crash_allowance', f"{want['crashed_runs']} crashed runs exceed max_crashed_runs {s.get('max_crashed_runs', 0)} but the case is not FAILED")
        if want['num_runs'] and want['crashed_runs'] == want['num_runs'] and s.get('final_eval_status') == PASSED:
            flag(case, 'passed_without_a_run', 'every run crashed but the case is PASSED')
    for case in sorted(set(summaries) - set(by_case)):
        flag(case, 'orphan_summary', 'summary for an eval case with no runs in this file')
    return {'eval_set_result_id': result.get('eval_set_result_id'), 'cases': len(by_case),
            'summaries': len(summaries), 'findings': findings,
            'recomputed': {c: recompute(r) for c, r in sorted(by_case.items())}}


def _snake(obj):
    if isinstance(obj, dict):
        return {re.sub(r'([A-Z])', lambda m: '_' + m[1].lower(), k): _snake(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_snake(v) for v in obj]
    return obj


def load(path: str) -> dict:
    with open(path, encoding='utf-8') as f:
        data = json.load(f)
    if isinstance(data, str):          # legacy double-encoded file
        data = json.loads(data)
    return _snake(data)
