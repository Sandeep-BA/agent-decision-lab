"""Why One SQS FIFO Message Can Block Its Entire Group. Author: Sandeep Belgavi. Synthetic inputs only."""
import json
class Queue:
    def __init__(self):
        self.messages=[dict(id=g+str(i),group=g,visible=0,receives=0) for i in range(1,4) for g in ('A','B')]
    def receive(self,now):
        seen=set()
        for m in self.messages:
            if m['group'] in seen:continue
            seen.add(m['group'])
            if m['visible']<=now:m['visible']=now+10;m['receives']+=1;return m['id']
        return None
    def delete(self,identifier):self.messages=[m for m in self.messages if m['id']!=identifier]
def run():
    q=Queue();trace=[]
    assert q.receive(0)=='A1';trace.append('A1 held until t=10')
    assert q.receive(0)=='B1';q.delete('B1')
    assert q.receive(1)=='B2';q.delete('B2')
    assert q.receive(2)=='B3';q.delete('B3')
    assert q.receive(3) is None
    assert q.receive(10)=='A1';q.delete('A1')
    assert q.receive(11)=='A2'
    return {'tested':True,'trace':trace+['B progressed independently','A1 redelivered before A2'],'remaining':q.messages}

if __name__=='__main__':print(json.dumps(run(),indent=2))
