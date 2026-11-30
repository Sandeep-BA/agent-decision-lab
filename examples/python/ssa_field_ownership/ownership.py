"""A small model of Kubernetes field ownership for scalar fields. Author: Sandeep Belgavi.

Rules follow the Kubernetes Server-Side Apply documentation (field management, conflicts,
transferring ownership): an apply that changes a field another manager owns is a conflict unless
forced; an apply that sets the same value shares ownership; an apply that omits a field it alone
owned removes it (or resets it to its default); a non-apply update takes ownership of every field
whose value it changes, without conflicts. Client-side apply is modelled as a three-way merge with
the last-applied annotation: values in the manifest always win. Only scalar fields are modelled.
"""

DEFAULTS = {'spec.replicas': 1}


class Conflict(Exception):
    pass


class LiveObject:
    def __init__(self):
        self.values, self.owners, self.last_applied, self.log = {}, {}, None, []

    def _own(self, field, manager, shared):
        if shared:
            self.owners.setdefault(field, set()).add(manager)
        else:
            self.owners[field] = {manager}

    def _disown(self, manager):
        for f in list(self.owners):
            self.owners[f].discard(manager)
            if not self.owners[f]:
                del self.owners[f]

    def server_side_apply(self, manager, config, force=False):
        conflicts = [f for f, v in config.items()
                     if f in self.values and self.values[f] != v and self.owners.get(f, set()) - {manager}]
        if conflicts and not force:
            self.log.append(('apply', manager, 'conflict', sorted(conflicts)))
            raise Conflict(', '.join(f'{f} (owned by {sorted(self.owners[f] - {manager})})' for f in sorted(conflicts)))
        previously = {f for f, o in self.owners.items() if manager in o}
        for f, v in config.items():
            changed = self.values.get(f) != v
            self.values[f] = v
            self._own(f, manager, shared=not changed)
        for f in previously - set(config):   # fields this manager stopped applying
            self.owners[f].discard(manager)
            if not self.owners[f]:
                del self.owners[f]
                if f in DEFAULTS:
                    self.values[f] = DEFAULTS[f]
                else:
                    self.values.pop(f, None)
        self.log.append(('apply', manager, 'forced' if conflicts else 'ok', dict(self.values)))

    def update(self, manager, changes):
        """A non-apply write (PUT, PATCH, a scale subresource update)."""
        for f, v in changes.items():
            if self.values.get(f) != v:
                self.values[f] = v
                self._own(f, manager, shared=False)
        self.log.append(('update', manager, 'ok', dict(self.values)))

    def client_side_apply(self, manager, config):
        last = self.last_applied or {}
        for f in set(last) - set(config):      # removed from the manifest since the last apply
            self.values.pop(f, None)
            if f in DEFAULTS:
                self.values[f] = DEFAULTS[f]
        changed = {f: v for f, v in config.items() if self.values.get(f) != v}
        self.values.update(config)
        for f in changed:
            self._own(f, manager, shared=False)
        self.last_applied = dict(config)
        self.log.append(('client-side apply', manager, 'ok', dict(self.values)))

    def owners_of(self, field):
        return sorted(self.owners.get(field, set()))


def lint_replicas(objects):
    """CI check over parsed manifests (dicts): a Deployment or StatefulSet that an HPA targets
    must not set spec.replicas, or every apply fights the autoscaler."""
    targets = {(o.get('metadata', {}).get('namespace', 'default'), o['spec']['scaleTargetRef']['kind'], o['spec']['scaleTargetRef']['name'])
               for o in objects if o.get('kind') == 'HorizontalPodAutoscaler'}
    problems = []
    for o in objects:
        key = (o.get('metadata', {}).get('namespace', 'default'), o.get('kind'), o.get('metadata', {}).get('name'))
        if key in targets and 'replicas' in o.get('spec', {}):
            problems.append(f'{key[1]}/{key[2]} in {key[0]} sets spec.replicas but is scaled by an HPA')
    return problems
