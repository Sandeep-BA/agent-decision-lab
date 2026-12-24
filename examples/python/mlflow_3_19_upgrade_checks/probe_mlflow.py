"""Measure two MLflow 3.19.0 behaviour changes against 3.18.2, offline. Author: Sandeep Belgavi.
1. /invocations error responses (scoring server): is a stack_trace field returned?
2. Tracking REST request bodies that protobuf cannot fully parse: partial message or error?
Run once per environment: pip install -r requirements-3.19.txt (or -3.18.txt), then python probe_mlflow.py.
All state lives in a temporary directory; no server is started and nothing is sent over the network."""
import json, os, sys, tempfile, warnings
warnings.filterwarnings('ignore')
tmp = tempfile.mkdtemp(prefix='mlf_probe_')
os.environ['MLFLOW_TRACKING_URI'] = 'sqlite:///' + os.path.join(tmp, 'mlflow.db').replace('\\', '/')
import mlflow, mlflow.pyfunc
out = {'mlflow': mlflow.__version__, 'python': sys.version.split()[0]}

class Refunds(mlflow.pyfunc.PythonModel):
    def predict(self, context, model_input, params=None):
        raise ValueError('refund rules table missing for CASE-7101')

path = os.path.join(tmp, 'model')
mlflow.pyfunc.save_model(path, python_model=Refunds())
from mlflow.pyfunc import scoring_server
app = scoring_server.init(mlflow.pyfunc.load_model(path))
try:
    import asyncio, httpx
    async def call():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://probe') as c:
            return await c.post('/invocations', json={'dataframe_split': {'columns': ['caseId'], 'data': [['CASE-7101']]}})
    r = asyncio.run(call())
    body = r.json()
    out['invocations'] = {'status': r.status_code, 'keys': sorted(body), 'has_stack_trace': 'stack_trace' in body,
                          'stack_trace_mentions_site_packages': 'site-packages' in body.get('stack_trace', '')}
except Exception as e:
    out['invocations'] = 'probe error: ' + repr(e)[:200]

# Tracking REST: a JSON body whose tag key holds an unpaired UTF-16 surrogate.
os.environ['_MLFLOW_SERVER_FILE_STORE'] = ''
os.environ['MLFLOW_BACKEND_STORE_URI'] = os.environ['MLFLOW_TRACKING_URI']
os.environ['_MLFLOW_SERVER_ARTIFACT_ROOT'] = os.path.join(tmp, 'artifacts')
from mlflow.server import app as tracking_app
tc = tracking_app.test_client()
exp = tc.post('/api/2.0/mlflow/experiments/create', json={'name': 'help-desk-evals'}).get_json()
run = tc.post('/api/2.0/mlflow/runs/create', json={'experiment_id': exp['experiment_id']}).get_json()['run']['info']['run_id']
raw = '{"key": "bad\\ud800key", "value": "v", "run_id": "%s"}' % run
r = tc.post('/api/2.0/mlflow/runs/set-tag', data=raw, content_type='application/json')
out['set_tag_unpaired_surrogate'] = {'status': r.status_code, 'body': (r.get_data(as_text=True) or '')[:220]}
raw3 = '{"run_id": "%s", "key": "channel", "value": "bad\\ud800value"}' % run
r3 = tc.post('/api/2.0/mlflow/runs/set-tag', data=raw3, content_type='application/json')
tags = tc.get('/api/2.0/mlflow/runs/get?run_id=' + run).get_json()['run']['data'].get('tags', [])
out['set_tag_surrogate_in_value'] = {'status': r3.status_code, 'body': (r3.get_data(as_text=True) or '')[:160], 'stored_channel_tag': [t for t in tags if t['key'] == 'channel']}
raw2 = '{"experiment_id": "%s", "max_results": "ten"}' % exp['experiment_id']
r2 = tc.post('/api/2.0/mlflow/runs/search', data=raw2, content_type='application/json')
out['runs_search_string_for_int'] = {'status': r2.status_code, 'body': (r2.get_data(as_text=True) or '')[:220]}
print(json.dumps(out, indent=1))
