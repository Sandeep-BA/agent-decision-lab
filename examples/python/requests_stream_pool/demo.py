"""Close Streamed Python Responses Before They Exhaust Connection Pools. Author: Sandeep Belgavi. Synthetic inputs only."""
import json, threading, time, importlib.metadata as metadata
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import requests
from requests.adapters import HTTPAdapter
class Handler(BaseHTTPRequestHandler):
    protocol_version='HTTP/1.1'
    def do_GET(self):
        body=b'synthetic-artifact'*64
        self.send_response(200);self.send_header('Content-Length',str(len(body)));self.end_headers()
        try:self.wfile.write(body)
        except (BrokenPipeError,ConnectionResetError):pass
    def log_message(self,*args):pass
def run():
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler);server.daemon_threads=True
    serving=threading.Thread(target=server.serve_forever,daemon=True);serving.start()
    session=requests.Session();session.trust_env=False
    session.mount('http://',HTTPAdapter(pool_maxsize=1,pool_block=True))
    url=f'http://127.0.0.1:{server.server_port}/';first=None;worker=None;done=threading.Event();started=threading.Event();errors=[]
    def second():
        started.set()
        try:
            with session.get(url,timeout=(2,2)) as r:assert r.status_code==200
        except Exception as e:errors.append(repr(e))
        finally:done.set()
    try:
        first=session.get(url,stream=True,timeout=(2,2))
        worker=threading.Thread(target=second,daemon=True);worker.start();assert started.wait(2)
        blocked=not done.wait(.2);assert blocked
        first.close();first=None
        assert done.wait(5),'pool not released';assert not errors,errors
        return {'tested':True,'requests':metadata.version('requests'),'urllib3':metadata.version('urllib3'),'blocked_before_close':blocked,'completed_after_close':True}
    finally:
        if first is not None:first.close()
        if worker:worker.join(5)
        session.close();server.shutdown();server.server_close();serving.join(5)

if __name__=='__main__':print(json.dumps(run(),indent=2))
