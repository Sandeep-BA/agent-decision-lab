"""Does embedding search separate a rule from its opposite? Author: Sandeep Belgavi."""
import json,math,sys,urllib.request
H='http://127.0.0.1:11434'
def post(p,d):
    r=urllib.request.Request(H+p,json.dumps(d).encode(),{'Content-Type':'application/json'});return json.load(urllib.request.urlopen(r,timeout=100))
# topic, positive passage, negated passage, paraphrase of the positive, query asking for positive items, query asking for negative items
T=[('refund','Signed copies can be refunded.','Signed copies cannot be refunded.','You can get your money back for signed copies.','Which items can be refunded?','Which items cannot be refunded?'),
('gift wrap','Boxed sets can be gift wrapped.','Boxed sets cannot be gift wrapped.','We offer gift wrapping for boxed sets.','What can be gift wrapped?','What cannot be gift wrapped?'),
('exchange','Damaged atlases are eligible for exchange.','Damaged atlases are not eligible for exchange.','You may swap a damaged atlas for another one.','What is eligible for exchange?','What is not eligible for exchange?'),
('delivery','School orders are delivered on Sundays.','School orders are not delivered on Sundays.','Sunday delivery is available for school orders.','What is delivered on Sundays?','What is not delivered on Sundays?'),
('discount','Magazines are included in the winter offer.','Magazines are not included in the winter offer.','The winter offer covers magazines.','What is included in the winter offer?','What is not included in the winter offer?'),
('stock','The poetry shelf is open to visitors.','The poetry shelf is not open to visitors.','Visitors can use the poetry shelf.','What is open to visitors?','What is not open to visitors?'),
('approval','Refunds over 500 need approval.','Refunds over 500 do not need approval.','Someone must approve refunds over 500.','Which refunds need approval?','Which refunds do not need approval?'),
('cancel','Preorders can be cancelled by phone.','Preorders can never be cancelled by phone.','Call us to cancel a preorder.','What can be cancelled by phone?','What can never be cancelled by phone?')]
def cos(a,b): return sum(x*y for x,y in zip(a,b))/math.sqrt(sum(x*x for x in a)*sum(y*y for y in b))
out={}
for model,qp,dp in (('nomic-embed-text','search_query: ','search_document: '),('all-minilm','','')):
    emb=lambda texts:post('/api/embed',{'model':model,'input':texts})['embeddings']
    docs=[p for t in T for p in (t[1],t[2])]; D=emb([dp+x for x in docs]); P=emb([dp+t[3] for t in T]); QP=emb([qp+t[4] for t in T]); QN=emb([qp+t[5] for t in T])
    rows=[]
    for i,t in enumerate(T):
        pos,neg=D[2*i],D[2*i+1]
        def rank(q): 
            s=sorted(range(len(docs)),key=lambda k:-cos(q,D[k])); return s
        rp,rn=rank(QP[i]),rank(QN[i])
        rows.append({'topic':t[0],'opposite':round(cos(pos,neg),3),'paraphrase':round(cos(pos,P[i]),3),'other_topics':round(max(cos(pos,D[k]) for k in range(len(docs)) if k//2!=i),3),
          'pos_query':[round(cos(QP[i],pos),3),round(cos(QP[i],neg),3)],'neg_query':[round(cos(QN[i],pos),3),round(cos(QN[i],neg),3)],'pos_ok':rp[0]==2*i,'neg_ok':rn[0]==2*i+1,'pair_top2_pos':set(rp[:2])=={2*i,2*i+1},'pair_top2_neg':set(rn[:2])=={2*i,2*i+1}})
    out[model]=rows; print(model); [print('  ',r) for r in rows]
    print('  opposite closer than paraphrase',sum(r['opposite']>r['paraphrase'] for r in rows),'pos first',sum(r['pos_ok'] for r in rows),'neg first',sum(r['neg_ok'] for r in rows),'pair top2',sum(r['pair_top2_pos'] for r in rows),sum(r['pair_top2_neg'] for r in rows))
json.dump({'texts':T,'results':out},open(sys.argv[1] if len(sys.argv)>1 else 'my_measured.json','w',encoding='utf-8',newline='\n'),indent=1)
