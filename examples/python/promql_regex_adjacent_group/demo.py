"""Prometheus 3.13.6 Fixes Regex Matches That Can Distort Alerts. Author: Sandeep Belgavi. Synthetic inputs only."""
import hashlib,json,os,pathlib,subprocess
def run():
    fixture=pathlib.Path(__file__).with_name('fixture.yml')
    outputs={}
    for version,key,expected in [('3.13.5','PROMTOOL_OLD',1),('3.13.6','PROMTOOL_NEW',0)]:
        executable=pathlib.Path(os.environ[key])
        actual=subprocess.run([str(executable),'--version'],capture_output=True,text=True,timeout=10)
        assert version in actual.stdout+actual.stderr
        p=subprocess.run([str(executable),'test','rules',str(fixture)],capture_output=True,text=True,timeout=30)
        assert (p.returncode==0)==(expected==0),(version,p.stdout,p.stderr)
        outputs[version]={'exit_code':p.returncode,'stdout':p.stdout,'stderr':p.stderr,'sha256':hashlib.sha256(executable.read_bytes()).hexdigest()}
    return {'tested':True,'fixture_sha256':hashlib.sha256(fixture.read_bytes()).hexdigest(),'versions':outputs}

if __name__=='__main__':print(json.dumps(run(),indent=2))
