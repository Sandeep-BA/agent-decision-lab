"""Model of how a Pod's CPU request and limit are filled in and checked.

Author: Sandeep Belgavi

This is a small Python model of three Kubernetes steps, written from the
v1.37.4 source (pkg/apis/core/v1/defaults.go and
plugin/pkg/admission/limitranger/admission.go) and the LimitRange concept page:

1. SetDefaults_LimitRangeItem: on the LimitRange object itself, a missing
   default limit becomes max, a missing defaultRequest becomes the default
   limit, and only then min.
2. SetDefaults_Pod: when a container sets a limit but no request, the request
   becomes the limit. This runs when the Pod is decoded, before admission.
3. LimitRanger mutating admission (Admit) fills each missing request and
   limit independently from the LimitRange defaults and records an annotation.
4. Pod object validation rejects request > limit (422 Invalid).
5. LimitRanger validating admission (Validate) checks min, max and
   maxLimitRequestRatio (403 Forbidden).

It was NOT run against a cluster. CPU is in millicores. Only one container
and one resource (cpu) are modelled.
"""
from __future__ import annotations

import json
import sys
from dataclasses import dataclass, field


@dataclass
class LimitRangeItem:
    max: int | None = None
    min: int | None = None
    default: int | None = None          # default limit
    default_request: int | None = None
    max_ratio: float | None = None      # maxLimitRequestRatio

    def defaulted(self) -> 'LimitRangeItem':
        """SetDefaults_LimitRangeItem, in source order."""
        d = LimitRangeItem(self.max, self.min, self.default, self.default_request, self.max_ratio)
        if d.default is None and d.max is not None:
            d.default = d.max
        if d.default_request is None and d.default is not None:
            d.default_request = d.default
        if d.default_request is None and d.min is not None:
            d.default_request = d.min
        return d


@dataclass
class Result:
    request: int | None
    limit: int | None
    annotation: str
    admitted: bool
    error: str = ''
    steps: list = field(default_factory=list)


def fmt(m: int | None) -> str:
    if m is None:
        return 'unset'
    return f'{m // 1000}' if m % 1000 == 0 else f'{m}m'


def admit(lr: LimitRangeItem | None, request: int | None, limit: int | None,
          container: str = 'app') -> Result:
    steps = [f'submitted request={fmt(request)} limit={fmt(limit)}']
    # 2. Pod defaulting (decode time, before admission)
    if limit is not None and request is None:
        request = limit
        steps.append(f'pod defaulting: request copied from limit -> {fmt(request)}')
    annotation = ''
    if lr is not None:
        d = lr.defaulted()
        steps.append(f'limitrange after defaulting: default={fmt(d.default)} '
                     f'defaultRequest={fmt(d.default_request)} min={fmt(d.min)} max={fmt(d.max)}')
        set_req = set_lim = False
        if limit is None and d.default is not None:
            limit, set_lim = d.default, True
        if request is None and d.default_request is not None:
            request, set_req = d.default_request, True
        notes = []
        if set_req:
            notes.append(f'cpu request for container {container}')
        if set_lim:
            notes.append(f'cpu limit for container {container}')
        if notes:
            annotation = 'LimitRanger plugin set: ' + '; '.join(notes)
            steps.append('limitranger filled: ' + '; '.join(notes))

    # object validation runs after mutating admission and before validating admission
    if request is not None and limit is not None and request > limit:
        return Result(request, limit, annotation, False,
                      f'Invalid value: "{fmt(request)}": must be less than or equal to cpu limit', steps)
    if lr is not None:
        # LimitRanger validating admission
        if d.min is not None:
            if request is None:
                return Result(request, limit, annotation, False,
                              f'minimum cpu usage per Container is {fmt(d.min)}.  No request is specified', steps)
            if request < d.min:
                return Result(request, limit, annotation, False,
                              f'minimum cpu usage per Container is {fmt(d.min)}, but request is {fmt(request)}', steps)
        if d.max is not None:
            if limit is None:
                return Result(request, limit, annotation, False,
                              f'maximum cpu usage per Container is {fmt(d.max)}.  No limit is specified', steps)
            if limit > d.max:
                return Result(request, limit, annotation, False,
                              f'maximum cpu usage per Container is {fmt(d.max)}, but limit is {fmt(limit)}', steps)
        if d.max_ratio is not None:
            if not request or not limit:
                return Result(request, limit, annotation, False,
                              'cpu max limit to request ratio needs both request and limit', steps)
            ratio = limit / request
            if ratio > d.max_ratio:
                return Result(request, limit, annotation, False,
                              f'cpu max limit to request ratio per Container is {d.max_ratio:g}, '
                              f'but provided ratio is {ratio:f}', steps)
    steps.append(f'admitted request={fmt(request)} limit={fmt(limit)}')
    return Result(request, limit, annotation, True, '', steps)


DOC_EXAMPLE = LimitRangeItem(max=1000, min=100, default=500, default_request=500)

CASES = [
    ('nothing set', DOC_EXAMPLE, None, None),
    ('limit only', DOC_EXAMPLE, None, 800),
    ('request only, below default limit', DOC_EXAMPLE, 300, None),
    ('request only, above default limit (doc example)', DOC_EXAMPLE, 700, None),
    ('request and limit set', DOC_EXAMPLE, 700, 700),
    ('limit above max', DOC_EXAMPLE, None, 2000),
    ('request below min', DOC_EXAMPLE, 50, 500),
    ('only max in LimitRange, nothing set', LimitRangeItem(max=1000), None, None),
    ('only min in LimitRange, nothing set', LimitRangeItem(min=250), None, None),
    ('ratio 2, request only', LimitRangeItem(default=1000, default_request=250, max_ratio=2), 250, None),
    ('no LimitRange, nothing set', None, None, None),
]

SAFER = {4: LimitRangeItem(max=2000, min=100, default=1000, default_request=250, max_ratio=4),
         10: LimitRangeItem(max=2000, min=100, default=1000, default_request=250, max_ratio=10)}
for _ratio, _lr in SAFER.items():
    for _req in (100, 200, 250, 700, 1000, 1200):
        CASES.append((f'safer shape, ratio {_ratio}, request only {fmt(_req)}', _lr, _req, None))


def run() -> list[dict]:
    rows = []
    for name, lr, req, lim in CASES:
        r = admit(lr, req, lim)
        rows.append({'case': name, 'request': fmt(r.request), 'limit': fmt(r.limit),
                     'admitted': r.admitted, 'annotation': r.annotation, 'error': r.error})
    return rows


def main(argv: list[str]) -> int:
    rows = run()
    if '--json' in argv:
        print(json.dumps(rows, indent=2))
        return 0
    for row in rows:
        verdict = 'ADMIT ' if row['admitted'] else 'REJECT'
        print(f"{verdict} {row['case']:<48} request={row['request']:<6} limit={row['limit']:<6} "
              f"{row['error'] if not row['admitted'] else row['annotation']}")
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
