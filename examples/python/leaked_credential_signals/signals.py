"""Find sign-in patterns that mean someone else holds an application credential. Author: Sandeep Belgavi.

Input: service principal sign-in records (synthetic here) with a time in seconds, the application,
the source address, the result and the resource the token was for. Three rules, taken from the
hunting guidance in Microsoft Threat Intelligence's 5 November 2026 report on agent-driven secret
abuse:
  1. a sign-in that failed with AADSTS7000215 (invalid client secret) or AADSTS7000222 (expired
     client secret), followed by a success for the same application ("a failure followed by a
     success is urgent");
  2. one address authenticating to three or more applications with mixed success;
  3. one application requesting tokens for Azure Resource Manager, Key Vault, Storage and Microsoft
     Graph within a short window.
The rules are heuristics: each finding is a lead to investigate, not proof of compromise.
"""
from collections import defaultdict

SECRET_FAILURES = {'AADSTS7000215': 'invalid client secret', 'AADSTS7000222': 'expired client secret'}
FAN_OUT = ('arm', 'keyvault', 'storage', 'graph')


def failure_then_success(records):
    out, last_fail = [], {}
    for r in sorted(records, key=lambda r: r['t']):
        if r['result'] in SECRET_FAILURES:
            last_fail[r['app']] = r
        elif r['result'] == 'success' and r['app'] in last_fail:
            f = last_fail.pop(r['app'])
            out.append({'rule': 'secret_failure_then_success', 'app': r['app'], 'failed_at': f['t'], 'failure': f['result'],
                        'success_at': r['t'], 'success_ip': r['ip'], 'same_ip': f['ip'] == r['ip'], 'severity': 'urgent'})
    return out


def one_address_many_apps(records, min_apps=3):
    by_ip = defaultdict(lambda: {'apps': set(), 'results': set()})
    for r in records:
        by_ip[r['ip']]['apps'].add(r['app'])
        by_ip[r['ip']]['results'].add('success' if r['result'] == 'success' else 'failure')
    return [{'rule': 'one_address_many_apps', 'ip': ip, 'apps': sorted(v['apps']), 'mixed_success': len(v['results']) == 2, 'severity': 'high'}
            for ip, v in sorted(by_ip.items()) if len(v['apps']) >= min_apps and len(v['results']) == 2]


def resource_fan_out(records, window_s=600):
    out = []
    by_app = defaultdict(list)
    for r in sorted(records, key=lambda r: r['t']):
        if r['result'] == 'success':
            by_app[r['app']].append(r)
    for app, rs in sorted(by_app.items()):
        for i, start in enumerate(rs):
            seen = {r['resource'] for r in rs[i:] if r['t'] - start['t'] <= window_s}
            if all(x in seen for x in FAN_OUT):
                out.append({'rule': 'resource_fan_out', 'app': app, 'from': start['t'], 'window_s': window_s, 'resources': sorted(seen), 'severity': 'high'})
                break
    return out


def findings(records):
    return failure_then_success(records) + one_address_many_apps(records) + resource_fan_out(records)


def exposure_end(revoked_at, last_token_issued_at, max_token_lifetime_s=90 * 60):
    """Removing a credential stops new tokens; tokens already issued stay valid until they expire.
    Microsoft documents a default access token lifetime of 60 to 90 minutes, so use the upper end."""
    return max(revoked_at, last_token_issued_at + max_token_lifetime_s)


RESPONSE_ORDER = [
    ('contain', 'Block the source address for workload identities with Conditional Access where licensed; disable the service principal if the app can stop.'),
    ('remove credentials', 'Delete every client secret, certificate and federated credential on the application, including any the attacker added; deleting the commit does nothing.'),
    ('wait out or revoke tokens', 'Issued access tokens stay valid until expiry; revoke user sessions and personal access tokens the attacker could have created.'),
    ('rotate downstream', 'Rotate everything the application could read: Key Vault secrets, storage keys, connection strings, AI service keys.'),
    ('hunt', 'Search sign-in, Key Vault, Storage, Graph and DevOps audit logs as far back as retention allows; the leak may predate the alert.'),
    ('replace the credential type', 'Move the workload to a managed identity or workload identity federation so there is no long-lived secret to leak.'),
]
