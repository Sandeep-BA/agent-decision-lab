// Author: Sandeep Belgavi. Which responses does Chrome reuse without asking? No request interception, so the HTTP cache stays on.
const http=require('node:http'),fs=require('node:fs');const {chromium}=require('playwright-core');
const hits={},conds={};const ago=s=>new Date(Date.now()-s*1000).toUTCString();
const cases={
 lm100:()=>({'Last-Modified':ago(100)}), lm100day:()=>({'Last-Modified':ago(100*86400)}), none:()=>({}), etagonly:()=>({'ETag':'"v1"'}), lm_nocache:()=>({'Last-Modified':ago(100*86400),'Cache-Control':'no-cache'}),
 lm_nostore:()=>({'Last-Modified':ago(100*86400),'Cache-Control':'no-store'}), lm_maxage0:()=>({'Last-Modified':ago(100*86400),'Cache-Control':'max-age=0'}), lm_private:()=>({'Last-Modified':ago(100*86400),'Cache-Control':'private'}), lm_mustrev:()=>({'Last-Modified':ago(100*86400),'Cache-Control':'must-revalidate'}), maxage2:()=>({'Cache-Control':'max-age=2'}), lm_future:()=>({'Last-Modified':ago(-3600)}),
};
const codes={s404:404,s500:500,s200q:200,s302:302};
const srv=http.createServer((q,s)=>{const u=new URL(q.url,'http://x');const k=u.pathname.slice(1);if(k===''||k==='favicon.ico'){s.setHeader('Content-Type','text/html');s.setHeader('Cache-Control','no-store');return s.end('<p>probe</p>');}
 hits[k]=(hits[k]||0)+1;if(q.headers['if-modified-since']||q.headers['if-none-match'])conds[k]=(conds[k]||0)+1;
 const h=(cases[k]||(()=>({'Last-Modified':ago(100*86400)})))();for(const [a,b]of Object.entries(h))s.setHeader(a,b);s.setHeader('Content-Type','application/json');s.statusCode=codes[k]||200;s.end(JSON.stringify({k,n:hits[k]}));});
(async()=>{await new Promise(r=>srv.listen(0,'127.0.0.1',r));const o='http://127.0.0.1:'+srv.address().port;
 const b=await chromium.launch({channel:'chrome',headless:true});const ctx=await b.newContext();const p=await ctx.newPage();await p.goto(o+'/');
 const get=(k,opt)=>p.evaluate(async([k,opt])=>{const r=await fetch('/'+k,opt);return (await r.json()).n;},[k,opt||{}]);const wait=ms=>new Promise(r=>setTimeout(r,ms));
 const res={chrome:b.version(),immediate:{},window:[]};
 for(const k of [...Object.keys(cases),'s404','s500']){const seen=[];for(let i=0;i<3;i++){seen.push(await get(k));await wait(60);}res.immediate[k]={served:seen,hits:hits[k],conditional:conds[k]||0};}
 // window: Last-Modified 100 s before Date -> 10 % is 10 s
 for(const [age,name] of [[100,'w100'],[50,'w50'],[200,'w200']]){cases[name]=()=>({'Last-Modified':ago(age)});}
 const t0=Date.now();await Promise.all(['w100','w50','w200'].map(k=>get(k)));const first={};
 while(Date.now()-t0<26000){for(const k of ['w100','w50','w200']){if(first[k])continue;const n=await get(k);if(n>1)first[k]=((Date.now()-t0)/1000).toFixed(1);}await wait(250);}
 res.window=first;
 await get('fresh1');res.modes={};for(const m of ['default','no-cache','reload','no-store','force-cache']){const before=hits['fresh1'];await get('fresh1',{cache:m});res.modes[m]=hits['fresh1']-before;}
 console.log(JSON.stringify(res,null,1));fs.writeFileSync(process.argv[2]||'my_chrome.json',JSON.stringify(res,null,1));await b.close();srv.close();})();
