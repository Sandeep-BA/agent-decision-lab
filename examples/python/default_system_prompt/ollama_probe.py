"""How many prompt tokens does an empty-looking request carry? Author: Sandeep Belgavi."""
import json,sys,urllib.request
H='http://127.0.0.1:11434'
def post(p,d):
    r=urllib.request.Request(H+p,json.dumps(d).encode(),{'Content-Type':'application/json'});return json.load(urllib.request.urlopen(r,timeout=100))
O={'temperature':0,'seed':27,'num_predict':40}
U={'role':'user','content':'Who created you? Answer in one sentence.'}
def chat(m,msgs): 
    d=post('/api/chat',{'model':m,'messages':msgs,'stream':False,'options':O});return d['prompt_eval_count'],d['message']['content'].strip()
out={'ollama':json.load(urllib.request.urlopen(H+'/api/version'))['version'],'rows':[]}
D='You are Qwen, created by Alibaba Cloud. You are a helpful assistant.'
for m in ('qwen2.5:1.5b','qwen2.5:0.5b-instruct','llama3.2:latest'):
    for name,msgs in (('no system message',[U]),('empty system message',[{'role':'system','content':''},U]),('one space',[{'role':'system','content':' '},U]),('default text sent explicitly',[{'role':'system','content':D},U]),('own system message',[{'role':'system','content':'You are the help desk assistant of Belgavi Book Store.'},U]),('system message after user',[U,{'role':'system','content':'You are the help desk assistant of Belgavi Book Store.'}])):
        n,t=chat(m,msgs); out['rows'].append([m,name,n,t]); print(m,'|',name,'|',n,'|',t[:150].replace('\n',' '))
    raw=post('/api/generate',{'model':m,'prompt':U['content'],'raw':True,'stream':False,'options':O}); print(m,'| raw |',raw['prompt_eval_count'],'|',raw['response'][:100].replace('\n',' ')); out['rows'].append([m,'raw, no template',raw['prompt_eval_count'],raw['response']])
    g=post('/api/generate',{'model':m,'prompt':U['content'],'system':'','stream':False,'options':O}); print(m,'| generate system="" |',g['prompt_eval_count'],'|',g['response'][:100].replace('\n',' ')); out['rows'].append([m,'generate, system empty',g['prompt_eval_count'],g['response']])
    c=post('/v1/chat/completions',{'model':m,'messages':[U],'temperature':0,'seed':27,'max_tokens':40}); print(m,'| openai route |',c['usage']['prompt_tokens'],'|',c['choices'][0]['message']['content'][:100].replace('\n',' ')); out['rows'].append([m,'OpenAI-compatible route, no system',c['usage']['prompt_tokens'],c['choices'][0]['message']['content']])
json.dump(out,open(sys.argv[1] if len(sys.argv)>1 else 'my_measured.json','w',encoding='utf-8',newline='\n'),indent=1,ensure_ascii=False)
