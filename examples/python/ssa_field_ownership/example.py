"""A Deployment manifest with replicas meets an autoscaler. Author: Sandeep Belgavi."""
import json
from ownership import LiveObject, Conflict, lint_replicas

MANIFEST = {'spec.replicas': 3, 'spec.template.image': 'catalog-api:1.8.2'}
NO_REPLICAS = {'spec.template.image': 'catalog-api:1.8.2'}

DEPLOY = {"apiVersion": "apps/v1", "kind": "Deployment", "metadata": {"name": "catalog-api", "namespace": "shop"}, "spec": {"replicas": 3}}
HPA_OBJ = {"apiVersion": "autoscaling/v2", "kind": "HorizontalPodAutoscaler", "metadata": {"name": "catalog-api", "namespace": "shop"},
           "spec": {"scaleTargetRef": {"apiVersion": "apps/v1", "kind": "Deployment", "name": "catalog-api"}, "minReplicas": 2, "maxReplicas": 10}}

HPA = 'autoscaler'   # the field manager of the autoscaler's writes; check managedFields on your cluster


def step(obj, label, fn):
    try:
        fn()
        result = 'ok'
    except Conflict as e:
        result = 'conflict: ' + str(e)
    return {'step': label, 'result': result, 'replicas': obj.values.get('spec.replicas'), 'replica_owners': obj.owners_of('spec.replicas')}


def scenario_client_side():
    o = LiveObject()
    return [step(o, 'CI: kubectl apply (client-side), replicas 3', lambda: o.client_side_apply('kubectl-client-side-apply', MANIFEST)),
            step(o, 'autoscaler scales to 7', lambda: o.update(HPA, {'spec.replicas': 7})),
            step(o, 'CI: kubectl apply again', lambda: o.client_side_apply('kubectl-client-side-apply', MANIFEST)),
            step(o, 'autoscaler scales to 7 again', lambda: o.update(HPA, {'spec.replicas': 7}))]


def scenario_server_side(force):
    o = LiveObject()
    return [step(o, 'CI: kubectl apply --server-side, replicas 3', lambda: o.server_side_apply('ci', MANIFEST)),
            step(o, 'autoscaler scales to 7', lambda: o.update(HPA, {'spec.replicas': 7})),
            step(o, 'CI: apply again' + (' with --force-conflicts' if force else ''), lambda: o.server_side_apply('ci', MANIFEST, force=force))]


def scenario_remove_too_early():
    o = LiveObject()
    return [step(o, 'CI: server-side apply, replicas 3', lambda: o.server_side_apply('ci', MANIFEST)),
            step(o, 'CI: apply manifest without replicas before the autoscaler wrote', lambda: o.server_side_apply('ci', NO_REPLICAS))]


def scenario_handover():
    o = LiveObject()
    return [step(o, 'CI: server-side apply, replicas 3', lambda: o.server_side_apply('ci', MANIFEST)),
            step(o, 'handover-to-hpa applies replicas 3 only', lambda: o.server_side_apply('handover-to-hpa', {'spec.replicas': 3})),
            step(o, 'CI: apply manifest without replicas', lambda: o.server_side_apply('ci', NO_REPLICAS)),
            step(o, 'autoscaler scales to 7', lambda: o.update(HPA, {'spec.replicas': 7})),
            step(o, 'CI: apply manifest without replicas again', lambda: o.server_side_apply('ci', NO_REPLICAS))]


def main():
    out = {'client_side_apply': scenario_client_side(), 'server_side_apply': scenario_server_side(False),
           'server_side_apply_forced': scenario_server_side(True), 'remove_replicas_too_early': scenario_remove_too_early(),
           'documented_handover': scenario_handover(),
           'ci_lint': {'with_replicas': lint_replicas([DEPLOY, HPA_OBJ]), 'without_replicas': lint_replicas([dict(DEPLOY, spec={}), HPA_OBJ])}}
    print(json.dumps(out, indent=2))
    return out


if __name__ == '__main__':
    main()
