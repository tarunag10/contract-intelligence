"""Static assets bundled in both the wheel and offline runner."""
from .lifecycle_page import JS as LIFE
from .counsel_page import JS as COUNSEL
from .studio_page import JS as STUDIO

HTML = """<!doctype html>
<html lang="en-GB"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Contract Intelligence · Negotiations</title><link rel="stylesheet" href="/app.css">
<header><b>Contract Intelligence</b> &nbsp; / &nbsp; Local workspace <button id="lock">Lock</button></header>
<main><p id="notice" role="status" aria-live="polite"></p>
<section id="gate"><h1>Contract workspace</h1>
<p>Draft from examples, compare negotiating positions, verify documents and record decisions on fictional services matters.</p>
<p>Use fictional inputs only. Ordinary storage is unencrypted. Protect all downloads. All drafts require human review.</p>
<label>Workspace access token<input id="token" type="password" autocomplete="off"></label>
<button id="unlock">Open workspace</button></section>
<div hidden id="desk"><aside><h2>Tools</h2><nav aria-label="Tools">
<button id="portfolio">Lifecycle dashboard</button><button id="life" hidden>New lifecycle matter</button>
<button id="intake">Execution intake</button><button id="monitor">Legal source changes</button><button id="executed">Execution history</button><button id="obligations">Obligation dates</button><button id="closing">Closing conditions</button>
<button id="agreement">Agreement packs</button><button id="precedents">Precedent library</button><button id="bank">Clause bank</button>
<button id="counsel">Commercial review</button><button id="transaction">Transaction drafts</button><button id="pageCheck">Check OCR</button><button id="exposure">Model exposure</button><button id="evaluate">Quality checks</button>
<button id="templates">Draft a contract</button><button id="custom">Custom template</button><button id="positions">Negotiation library</button>
<button id="pack">Review a pack</button><button id="sourceCheck">Review an authority</button><button id="wordCheck">Check a redline</button>
<button id="documents">Verify and edit</button><button id="laws">Jurisdiction checks</button>
</nav><small id="role"></small><h2>Matters</h2><button id="new">+ New exercise</button>
<nav id="list" aria-label="Saved matters"></nav>
<label>Reviewer label<input id="actor" maxlength="128" value="Sample reviewer"></label>
<small>Fictional records only · Draft choices never authorise external action.</small></aside>
<article id="work" tabindex="-1"></article></div></main><script src="/app.js"></script><script src="/studio.js"></script><script src="/counsel.js"></script><script src="/life.js"></script></html>"""

CSS = """
*{box-sizing:border-box;min-width:0;overflow-wrap:anywhere}
body{margin:0;background:#f6f5ef;color:#183444;font:16px/1.52 system-ui}
header{background:#153445;color:white;padding:18px 5%;line-height:44px}
header button{float:right;margin:0}
main{margin:auto;width:92%;max-width:1450px;padding-bottom:60px}
#gate{max-width:580px;margin:7vh auto;padding:4%;background:white;border-top:5px solid #17776a}
#desk:not([hidden]){display:grid;grid-template-columns:215px 1fr;gap:4%}
h1,h2{font:normal 2.3rem/1.12 Georgia,serif;margin:.6em 0}
h2{font-size:1.6rem}h3{margin-top:0}label,small{display:block;margin:1em 0}
button,input,textarea,select{font:inherit;border-radius:5px;padding:9px;border:1px solid #8b9c9c;color:inherit;background:white}
input,textarea,select{width:100%;display:block;margin:.4em 0}
textarea,pre{font:14px/1.55 monospace;white-space:pre-wrap;overflow-wrap:anywhere}
button{cursor:pointer;background:#08635b;color:white;margin:4px 6px 4px 0;border-color:transparent}
button:hover{background:#153445}nav button{background:white;color:#153445;text-align:left;width:100%}
nav button:hover{color:white}:focus-visible{outline:3px solid #ca601a;outline-offset:2px}
article:focus{outline:none}section,details{background:white;padding:20px;margin:18px 0;border:1px solid #dddcd5;border-radius:8px}
summary{cursor:pointer;font-weight:bold}.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:15px}
.grid div{border-top:3px solid #81b4a7;padding-top:8px}
#notice{position:sticky;top:0;background:#fff0cf;color:#613a00;z-index:1}
#notice:not(:empty){padding:12px}small{color:#435f6a}
@media(max-width:820px){#desk:not([hidden]),.grid{display:block}header button{float:none;margin-left:6px}}
"""

JS = r"""
'use strict';
const $=id=>document.getElementById(id), work=$('work'), base='/matters';
let canEdit=false,canReview=false,canExport=false;
let token='', busy=false;
function notice(text){$('notice').textContent=text}
function add(parent,tag,text=''){
  const el=document.createElement(tag);el.textContent=text;parent.append(el);return el
}
function button(parent,text,fn){
  const el=add(parent,'button',text);el.onclick=()=>task(fn);return el
}
function field(parent,label,value,rows=0){
  const el=add(add(parent,'label',label),rows?'textarea':'input');
  if(rows)el.rows=rows;el.value=value;return el
}
function details(parent,title){
  const d=add(parent,'details');add(d,'summary',title);return d
}
async function task(fn){
  if(busy)return;
  busy=true;notice('Working…');
  try{await fn();notice('')}
  catch(e){notice(e instanceof SyntaxError?'Check the JSON syntax.':e.message)}
  finally{busy=false}
}
async function api(path,data,download=false){
  const headers={'X-Workspace-Token':token};
  if(data)headers['Content-Type']='application/json';
  const res=await fetch('/api/v1'+path,{headers,method:data?'POST':'GET',body:data?JSON.stringify(data):undefined});
  if(!res.ok)throw Error(await res.json());
  if(!download)return res.json();
  const a=document.createElement('a');
  a.href=URL.createObjectURL(await res.blob());
  a.download=res.headers.get('Content-Disposition').split('"')[1];
  a.click();setTimeout(()=>URL.revokeObjectURL(a.href),30000)
}
async function refresh(){
  const rows=await api(base);$('list').replaceChildren();
  for(const row of rows)button($('list'),row.title+' · r'+row.revision,()=>openRow(row.id));
  return rows
}
async function openRow(id,n){
  const row=await api(base+'/'+id+(n?'/revisions/'+n:''));
  await display(row,!!n)
}
const pretty=x=>JSON.stringify(x,null,2);
async function create(){
  const example=await api('/demo');
  work.replaceChildren();add(work,'h1','New services negotiation');
  add(work,'p','Start with a fictional customer and a supplier counter. The figures describe a training exercise, not an approved position.');
  const title=field(work,'Matter title',example.title);
  const form=details(work,'Inspect or edit fictional inputs');
  const request=field(form,'Customer request',pretty(example.request),15);
  const counter=field(form,'Supplier counterproposal',pretty(example.counter),12);
  button(work,'Create matter',async()=>{
    // Submit raw JSON fragments for server-side duplicate-key checks.
    const payload='{"title":'+JSON.stringify(title.value)+',"actor":'+JSON.stringify($('actor').value)+
      ',"request":'+request.value+',"counter":'+counter.value+'}';
    const res=await fetch('/api/v1/matters',{method:'POST',headers:{'X-Workspace-Token':token,'Content-Type':'application/json'},body:payload});
    if(!res.ok)throw Error(await res.json());
    await display(await res.json(),false)
  });
  work.focus()
}
async function display(row,old){
  if(row.data.kind==='lifecycle')return lifeDisplay(row,old);
  const path=base+'/'+row.id, rev=path+'/revisions/'+row.revision, report=row.data.report;
  const history=await api(path+'/history');await refresh();
  work.replaceChildren();add(work,'h1',row.title);
  add(work,'small','Matter ID · '+row.id);
  add(work,'small','Revision '+row.revision+' · '+row.actor+' · '+row.created_at);
  if(old)button(work,'Read only · Open latest revision',()=>openRow(row.id));
  add(work,'strong',report.status.replaceAll('_',' '));
  const summary=add(work,'section');
  add(summary,'h2',report.blockers.length?'Outstanding checks':'Consolidated draft for review');
  for(const b of report.blockers)add(summary,'p',b);
  for(const risk of Object.values(report.risks))add(summary,'p',risk);
  if(canExport)button(summary,'Download review ZIP',()=>api(rev+'/export',null,true));
  if(canExport)button(summary,'Include Word files',()=>api(rev+'/word',null,true));
  const log=details(work,'Revision history · '+history.length);
  for(const h of history.slice().reverse())button(log,'r'+h.revision+' · '+h.actor+' · '+h.created_at,()=>openRow(row.id,h.revision));
  add(log,'pre',pretty(row.data.history));
  const docs=details(work,'Full documents and evidence');
  add(docs,'pre',pretty(row.data.request));
  for(const [v,pack] of Object.entries(report.versions)){
    for(const [name,text] of Object.entries(pack))add(details(docs,v+' · '+name),'pre',text)
  }
  add(details(docs,'Line comparisons and hashes'),'pre',pretty(report.diff));
  const save=async(route,fields)=>display(await api(path+'/'+route,{actor:$('actor').value,revision:row.revision,...fields}),false);
  if(!old)add(work,'small','Save one change at a time. Recording a choice reloads all fields.');
  for(const change of report.diff.changes){
    const section=add(work,'section'), unit=change.unit;
    add(section,'h2',unit+' · '+change.state);
    const grid=add(section,'div');grid.className='grid';
    for(const [v,label] of [['v1','Original'],['v2','Customer'],['v3','Supplier']]){
      const col=add(grid,'div');add(col,'strong',v+' · '+label);add(col,'p',change[v])
    }
    const last=report.history.slice().reverse().find(e=>e.unit===unit);
    if(last)add(section,'p',(last.snapshot_sha256===report.snapshot_sha256?'Recorded':'Stale')+' · '+
      last.action+' '+(last.version||'')+' · '+last.reason);
    else add(section,'b','Unresolved');
    if(!canReview||old||report.diff.blockers.length||!['MSA:8.1','SLA:2.2'].includes(unit))continue;
    const select=add(add(section,'label',unit+' draft choice'),'select');
    for(const [key,label] of [['','Choose…'],['v1','Original'],['v2','Customer'],['v3','Supplier'],['reject_counter','Reject counter'],['needs_more_facts','Request facts']]){
      add(select,'option',label).value=key
    }
    const reason=field(section,unit+' reasoning','',2);
    button(section,'Record '+unit,()=>{
      const k=select.value;
      if(!k||!reason.value.trim())throw Error('Choose a position and give a reason.');
      return save('decisions',{unit,reason:reason.value,snapshot_sha256:report.snapshot_sha256,
        action:k.startsWith('v')?'select_draft':k,version:k==='needs_more_facts'?null:k==='reject_counter'?'v3':k})
    })
  }
  if(canEdit&&!old){
    const edit=details(work,'Revise supplier wording');
    add(edit,'p','A changed counter requires fresh choices. Save each decision before moving to another clause. Saving reloads all fields.');
    const inputs=Object.entries(row.data.counter).map(([name,text])=>[name,field(edit,name,text,8)]);
    button(edit,'Save counterproposal',()=>save('counter',{counter:Object.fromEntries(inputs.map(([name,el])=>[name,el.value]))}))
  }
  work.focus()
}
$('unlock').onclick=()=>task(async()=>{
  token=$('token').value.trim();$('token').value='';
  const session=await api('/session');
  canEdit=['owner','admin','editor'].includes(session.role);
  canReview=['owner','admin','reviewer'].includes(session.role);
  canExport=session.role!=='viewer';
  $('life').hidden=$('new').hidden=!canEdit||!!session.matter_id;$('role').textContent='Workspace role · '+session.role+(session.encrypted?' · Encrypted database':' · Plaintext database');
  if(session.matter_id)$('role').textContent+=' · One matter only';
  if(session.user){$('actor').value=session.user;$('actor').readOnly=true}
  const rows=await refresh();$('gate').hidden=true;$('desk').hidden=false;
  if(rows.length)await openRow(rows[0].id);else if(canEdit)await create();else await templates()
});
$('token').onkeydown=e=>{if(e.key==='Enter')$('unlock').click()};
$('new').onclick=()=>task(create);
$('lock').onclick=()=>location.reload();
"""
ASSETS = {"/life.js": ("text/javascript", LIFE), "/counsel.js": ("text/javascript", COUNSEL), "/studio.js": ("text/javascript", STUDIO), "/": ("text/html; charset=utf-8", HTML), "/app.css": ("text/css", CSS), "/app.js": ("text/javascript", JS)}
