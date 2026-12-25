"""Image pull policy defaulting and what a mutable tag does to a rollout, as a pure-Python model.

Author: Sandeep Belgavi. Companion to *Kubernetes imagePullPolicy and Mutable Tags: Which Node Runs Which Image*.
`default_policy` mirrors SetDefaults_Container (pkg/apis/core/v1/defaults.go) and ParseImageName
(pkg/util/parsers/parsers.go) in Kubernetes v1.35.9. The image parser here is simplified: it does not validate
references or normalise docker.io names. `simulate` is a model of kubelet pull decisions, not a cluster run.
"""
import json
import sys


def parse_image(image: str):
    """Return (repo, tag, digest). If neither tag nor digest is given, tag is 'latest' (as ParseImageName does)."""
    name, digest = (image.split('@', 1) + [''])[:2]
    tag = ''
    last = name.rsplit('/', 1)[-1]
    if ':' in last:
        name, tag = name.rsplit(':', 1)
    if not tag and not digest:
        tag = 'latest'
    return name, tag, digest


def default_policy(image: str, explicit: str = '') -> str:
    """The policy stored on the container at creation time."""
    if explicit:
        if explicit not in ('Always', 'IfNotPresent', 'Never'):
            raise ValueError('imagePullPolicy must be Always, IfNotPresent or Never')
        return explicit
    _, tag, _ = parse_image(image)
    return 'Always' if tag == 'latest' else 'IfNotPresent'


def resolve(image, registry):
    """Digest the registry would serve for this reference right now."""
    repo, tag, digest = parse_image(image)
    return digest or registry[f'{repo}:{tag}']


def simulate(image, policy, registry, nodes):
    """For each node, return the digest its new container would run and whether the kubelet asked for a pull.

    nodes: {node: {reference: cached digest}}. IfNotPresent uses the cached copy for the same reference string;
    Never fails when nothing is cached; Always asks the runtime to resolve the reference at the registry.
    """
    out = {}
    for node, cache in nodes.items():
        cached = cache.get(image)
        if policy == 'Always' or (policy == 'IfNotPresent' and cached is None):
            out[node] = {'runs': resolve(image, registry), 'pulled': True}
        elif cached is not None:
            out[node] = {'runs': cached, 'pulled': False}
        else:
            out[node] = {'runs': None, 'pulled': False, 'error': 'ErrImageNeverPull'}
    return out


REG = {'shop.example/bookstore-api:2.4': 'sha256:bbbb', 'shop.example/bookstore-api:latest': 'sha256:bbbb'}
NODES = {  # node-a and node-b ran the first build pushed as 2.4 (sha256:aaaa); node-c is new.
    'node-a': {'shop.example/bookstore-api:2.4': 'sha256:aaaa'},
    'node-b': {'shop.example/bookstore-api:2.4': 'sha256:aaaa'},
    'node-c': {},
}

if __name__ == '__main__':
    for img in ('bookstore-api', 'bookstore-api:latest', 'bookstore-api:2.4', 'bookstore-api@sha256:bbbb',
                'bookstore-api:2.4@sha256:bbbb', 'bookstore-api:latest@sha256:bbbb', 'localhost:5000/bookstore-api'):
        print(f'{img:36} -> {default_policy(img)}')
    print('Tag 2.4 was re-pushed: registry now serves sha256:bbbb for it.')
    for img, pol in (('shop.example/bookstore-api:2.4', ''), ('shop.example/bookstore-api:2.4', 'Always'),
                     ('shop.example/bookstore-api:2.4', 'Never'), ('shop.example/bookstore-api@sha256:bbbb', '')):
        policy = default_policy(img, pol)
        res = simulate(img, policy, REG, NODES)
        print(f'{img} policy={policy}:', json.dumps({n: r.get('runs') or r.get('error') for n, r in res.items()}))
    print('Created with :2.4 then edited to :latest -> stored policy stays', default_policy('shop.example/bookstore-api:2.4'))
    sys.exit(0)
