"""Run the three rules over a synthetic morning of service principal sign-ins. Author: Sandeep Belgavi.

Run: python example.py   (prints JSON matching expected.json)
Addresses come from the documentation ranges of RFC 5737; application names are invented.
"""
import json
import signals

M = 60
OFFICE, CI, OUTSIDE = '198.51.100.10', '198.51.100.20', '203.0.113.77'


def morning():
    r = []
    add = lambda t, app, ip, result, res='arm': r.append({'t': t, 'app': app, 'ip': ip, 'result': result, 'resource': res})
    # Normal traffic: the order-sync job and the catalogue indexer sign in from known addresses.
    for t in range(0, 4 * 60 * M, 15 * M):
        add(t, 'order-sync', CI, 'success', 'storage')
        add(t + 30, 'catalogue-indexer', OFFICE, 'success', 'graph')
    # The returns-bot secret was rotated last week; a forgotten script still uses the old one.
    add(40 * M, 'returns-bot', OFFICE, 'AADSTS7000222')
    # Someone outside tries several leaked secrets, one of them stale, then one works.
    add(61 * M, 'report-export', OUTSIDE, 'AADSTS7000215')
    add(61 * M + 20, 'order-sync', OUTSIDE, 'AADSTS7000215')
    add(61 * M + 50, 'report-export', OUTSIDE, 'success', 'arm')
    add(62 * M, 'report-export', OUTSIDE, 'success', 'keyvault')
    add(63 * M, 'report-export', OUTSIDE, 'success', 'storage')
    add(64 * M, 'report-export', OUTSIDE, 'success', 'graph')
    add(65 * M, 'helpdesk-sync', OUTSIDE, 'success', 'arm')
    return r


if __name__ == '__main__':
    found = signals.findings(morning())
    print(json.dumps({'findings': found,
                      'exposure_end_if_removed_at_70_min': signals.exposure_end(70 * M, 64 * M),
                      'response_order': [s for s, _ in signals.RESPONSE_ORDER]}, indent=1))
