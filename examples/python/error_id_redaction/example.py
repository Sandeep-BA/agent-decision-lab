"""Return a fixed summary and an error id to remote callers; keep the exception in the log. Author: Sandeep Belgavi.

An original standard-library version of the pattern google/adk-python adopted in commit d61f428 (6 November 2026)
for its A2A executors and /trigger routes, plus an outgoing-payload scan for the fields that pattern does not cover.
Run: python example.py   (prints what a caller and the log see for three synthetic failures)
"""
from __future__ import annotations

import io, json, logging, os, re, uuid

DEBUG_ENV = 'BOOKSTORE_DEBUG_ERRORS'      # off unless set to 1/true/yes; never on a reachable deployment


def debug_enabled() -> bool:
    return os.environ.get(DEBUG_ENV, '').strip().lower() in ('1', 'true', 'yes')


def report(logger: logging.Logger, exc: BaseException, summary: str) -> dict:
    """Log the full exception under a new id and return the caller-facing body. `summary` must be a constant."""
    error_id = uuid.uuid4().hex[:12]
    logger.error('%s [error_id=%s]', summary, error_id, exc_info=exc)
    body = {'error': summary, 'error_id': error_id}
    if debug_enabled():
        body['detail'] = f'{type(exc).__name__}: {exc}'
    return body


LEAK_PATTERNS = {
    'windows_path': re.compile(r'[A-Za-z]:[\\/][^\s\'"]+'),
    'posix_path': re.compile(r'(?<![\w.:])/(?:home|srv|opt|usr|var|etc|tmp)/[^\s\'"]+'),
    'env_name': re.compile(r'\b[A-Z][A-Z0-9_]{3,}_(?:KEY|TOKEN|SECRET|PASSWORD|URL)\b'),
    'python_frame': re.compile(r'File "[^"]+", line \d+'),
    'site_packages': re.compile(r'site-packages'),
}


def scan_outgoing(payload) -> list:
    """Walk every string in an outgoing payload (task status, event fields, HTTP detail) and name what looks like host detail."""
    found = []

    def walk(v, path):
        if isinstance(v, dict):
            for k, x in v.items():
                walk(x, path + '.' + str(k))
        elif isinstance(v, list):
            for i, x in enumerate(v):
                walk(x, f'{path}[{i}]')
        elif isinstance(v, str):
            for name, rx in LEAK_PATTERNS.items():
                if rx.search(v):
                    found.append((path, name))
    walk(payload, '$')
    return found


def handle(case: str, logger: logging.Logger) -> dict:
    """A help-desk tool endpoint with three synthetic failure modes."""
    try:
        if case == 'missing_config':
            raise FileNotFoundError(2, 'No such file or directory', 'C:/srv/bookstore/returns-agent/config/refund-gateway.json')
        if case == 'bad_env':
            raise KeyError('REFUND_GATEWAY_TOKEN')
        if case == 'echo_payload':
            raise ValueError("cannot parse order line {'isbn': '9780306406157', 'note': 'call Geetha on ext 4411'}")
        return {'ok': True}
    except Exception as e:  # top-level boundary: the only place exception text is turned into a response
        return report(logger, e, 'Tool execution failed.')


def demo():
    buf = io.StringIO()
    logger = logging.getLogger('bookstore.helpdesk')
    logger.handlers[:] = [logging.StreamHandler(buf)]
    logger.propagate = False
    out = {}
    for case in ('missing_config', 'bad_env', 'echo_payload'):
        body = handle(case, logger)
        out[case] = {'keys': sorted(body), 'error': body['error'], 'id_len': len(body['error_id']), 'leaks_in_response': scan_outgoing(body),
                     'id_in_log': f"[error_id={body['error_id']}]" in buf.getvalue()}
    out['log_has_path'] = 'refund-gateway.json' in buf.getvalue()
    # What the pattern does not cover: a structured error field built elsewhere and relayed as is.
    event = {'author': 'returns_agent', 'error_code': 'TOOL_ERROR', 'error_message': "[Errno 2] No such file or directory: 'C:/srv/bookstore/returns-agent/config/refund-gateway.json'"}
    out['relayed_event_leaks'] = scan_outgoing({'events': [event]})
    return out


if __name__ == '__main__':
    print(json.dumps(demo(), indent=2))
