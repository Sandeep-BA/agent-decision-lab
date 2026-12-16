"""Model of the headers an identity-forwarding proxy sends to a backend, before and after the Argo CD 3.6.7 fix.

Author: Sandeep Belgavi. Original model of the behaviour described in advisory GHSA-fjhc-m6c2-3224 and commit
c7cc018; no Argo CD code is copied. Headers are a dict of name -> list of values. Usage: python header_model.py
"""
import json

APP, PROJECT = 'Argocd-Application-Name', 'Argocd-Project-Name'
CLUSTER_NAME, CLUSTER_URL = 'Argocd-Target-Cluster-Name', 'Argocd-Target-Cluster-URL'
USER_ID, USERNAME, GROUPS = 'Argocd-User-Id', 'Argocd-Username', 'Argocd-User-Groups'
CONDITIONAL = (CLUSTER_NAME, CLUSTER_URL, USER_ID, USERNAME, GROUPS)


def _set_known(out, user, app):
    """Set only the values the server has, as prepareRequest does in both versions."""
    if app.get('dest_name'):
        out[CLUSTER_NAME] = [app['dest_name']]
    if app.get('dest_server'):
        out[CLUSTER_URL] = [app['dest_server']]
    if user.get('id'):
        out[USER_ID] = [user['id']]
    if user.get('username'):
        out[USERNAME] = [user['username']]
    if user.get('groups'):
        out[GROUPS] = [','.join(user['groups'])]
    return out


def prepare_before(incoming, user, app):
    out = {k: list(v) for k, v in incoming.items()}
    return _set_known(out, user, app)


def prepare_after(incoming, user, app):
    out = {k: list(v) for k, v in incoming.items()}
    for h in (APP, PROJECT):
        if h in out:
            out[h] = out[h][:1]                 # only the authorized value
    for h in CONDITIONAL:
        out.pop(h, None)                        # never forward a client value
    return _set_known(out, user, app)


# Synthetic people and applications for the examples (Belgavi's Book Store help desk).
USERS = {
    'jenya': {'id': 'u-jenya', 'username': 'jenya', 'groups': ['support']},          # SSO user with groups
    'geetha': {'id': 'geetha', 'username': 'geetha', 'groups': []},                  # local account, no groups
    'anonymous': {'id': '', 'username': '', 'groups': []},                           # anonymous access enabled
}
APPS = {
    'by-name': {'name': 'returns-api', 'project': 'helpdesk', 'dest_name': 'in-cluster'},
    'by-server': {'name': 'returns-api', 'project': 'helpdesk', 'dest_server': 'https://kubernetes.default.svc'},
}


def forged(extra):
    base = {APP: ['helpdesk:returns-api'], PROJECT: ['helpdesk']}
    base.update(extra)
    return base


CASES = [
    ('jenya forges groups', 'jenya', 'by-name', forged({GROUPS: ['refunds-approvers']})),
    ('geetha forges groups', 'geetha', 'by-name', forged({GROUPS: ['refunds-approvers']})),
    ('geetha forges the cluster URL', 'geetha', 'by-name', forged({CLUSTER_URL: ['https://10.0.0.9:6443']})),
    ('geetha forges the cluster name', 'geetha', 'by-server', forged({CLUSTER_NAME: ['other-cluster']})),
    ('anonymous forges a username', 'anonymous', 'by-name', forged({USERNAME: ['admin'], USER_ID: ['admin']})),
    ('geetha repeats the project header', 'geetha', 'by-name', forged({PROJECT: ['helpdesk', 'platform']})),
]


def table():
    rows = []
    for name, u, a, headers in CASES:
        before, after = prepare_before(headers, USERS[u], APPS[a]), prepare_after(headers, USERS[u], APPS[a])
        keys = sorted(set(headers) - {APP})
        rows.append({'case': name, 'before': {k: before.get(k) for k in keys}, 'after': {k: after.get(k) for k in keys}})
    return rows


if __name__ == '__main__':
    print(json.dumps(table(), indent=1))
