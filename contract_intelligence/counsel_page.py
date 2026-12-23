"""Workspace screens for counsel and assurance tools."""
JS = r"""
'use strict';
async function rawReview(path,body){
  const res=await fetch('/api/v1/'+path,{method:'POST',headers:{'X-Workspace-Token':token,'Content-Type':'application/json'},body});
  if(!res.ok)throw Error(await res.json());
  return res.json()
}
function renderReview(out,r,name){
  if(!r.status)throw Error('Supply an assessment request.');
  add(out,'h2','Result · '+r.status);
  for(const reason of r.blockers||[])add(out,'p',typeof reason==='string'?reason:pretty(reason));
  if(r.legal_blockers){add(out,"h3","Legal review pending");for(const b of r.legal_blockers)add(out,"p",b.replaceAll("_"," "))}
  if(r.narrative||r.text){
    add(out,'pre',r.narrative||r.text);
    if(r.status!=='blocked'||r.narrative)download(out,'Save internal draft',r.narrative||r.text,name+'.txt')
  }
  if(r.negotiation)add(out,'pre',pretty(r.negotiation));
  if(r.commercial){
    for(const k of ['key_terms','interactions','issues','recommendations','coverage','decisions'])
      add(details(out,k.replace('_',' ')),'pre',pretty(r.commercial[k]));
    add(details(out,'Jurisdiction evidence'),'pre',pretty(r.questions))
  }else add(out,'pre',pretty(r));
  download(out,'Save evidence record',pretty(r),name+'.json')
}
async function exampleTool(name,title,description){
  const transaction=name==='transaction';
  const sample=await api('/'+name,{action:transaction?'catalogue':'example'});
  screen(title,description+' Replace all fictional values before use.');
  const form=add(work,'div');
  const menu=transaction?pick(form,'Instrument',sample.forms.map(f=>[f.id,f.title])):null;
  const body=add(form,'section');
  function load(){
    body.replaceChildren();
    const f=menu&&sample.forms.find(f=>f.id===menu.value);
    if(f)add(details(body,'Fields, roles and options'),'pre',pretty({roles:f.roles,fields:f.fields,options:f.options}));
    const editor=field(body,'Editable example',pretty(f?f.example:sample),19);
    button(body,'Run check',async()=>{
      const value=editor.value,out=reset(),report=await rawReview(name,value);
      if(value===editor.value)renderReview(out,report,name)
    });
    const reset=reportBox(body);
    editor.oninput=()=>{body.lastElementChild.hidden=true}
  }
  if(menu)menu.onchange=load;
  load()
}
async function counselScreen(){
  const sample=await api('/counsel',{action:'example'}),{modules}=await api('/jurisdiction',{action:'catalogue'});
  screen('Commercial review','Internal issue spotting only. Check every clause, governing law and source with counsel. Start with the fictional agreement or choose local documents.');
  const mode=pick(work,'Input',[['example','Fictional text · editable'],['files','My files · TXT, DOCX or supported PDF']]);
  const body=add(work,'section');
  function show(){
    body.replaceChildren();
    const local=mode.value==='files',c=sample.commercial;
    let version=0;
    const invalidate=()=>{version++;body.lastElementChild.hidden=true};
    body.oninput=invalidate;
    const role=pick(body,'Acting for',[['customer','Customer'],['supplier','Supplier']]);
    const objective=field(body,'Commercial objective',local?'':c.objective,2);
    const expected=field(body,'Required document IDs, comma separated',local?'':c.expected.join(', '));
    const scope=field(body,'Optional exact edit units, e.g. MSA:8.1','');
    const list=add(body,'div'),rows=new Set();
    function insert(d){
      const card=add(list,'fieldset'),id=field(card,'Document ID',d.id),v=field(card,'Version',d.version);
      const text=field(card,local?'File up to 700 KiB':'Source text',d.text,local?0:6);
      if(local){text.type='file';text.accept='.txt,.pdf,.docx'}
      const row={id,v,text};rows.add(row);
      button(card,'Remove document',()=>{rows.delete(row);card.remove();invalidate()})
    }
    (local?[{id:'',version:'',text:''}]:c.documents).forEach(insert);
    button(body,'Add document',()=>{insert({id:'',version:'',text:''});invalidate()});
    const scenario=field(body,'Optional GBP scenario JSON · paid, floor, claim and prior amounts',local?'':pretty(c.scenario),5);
    const asOf=field(body,'Assessment date',local?'':sample.as_of);asOf.type='date';
    const regime=pick(body,'Research route',[['','Commercial only'],...modules.map(m=>[m.id,m.id+' · '+m.scope])]);
    if(!local)regime.value='england-wales';
    const advanced=field(details(body,'Multiple regimes and source records'),'Optional questions array overrides the route above','',6);
    button(body,'Review documents',async()=>{
      const out=reset(),stamp=version,split=x=>x.value.split(',').map(s=>s.trim()).filter(Boolean);
      const req={action:'review',role:role.value,objective:objective.value,expected:split(expected)};
      if(scope.value.trim())req.scope=split(scope);
      const questions=regime.value?[{...sample.questions[0],id:regime.value}]:[];
      const payload={commercial:req,as_of:asOf.value};
      if(local)payload.files=[];else{payload.action='advise';req.documents=[]}
      for(const row of rows){
        const d={id:row.id.value,version:row.v.value};
        if(local){
          const file=row.text.files[0],content=await fileContent(file);
          payload.files.push({...d,name:file.name,content})
        }else req.documents.push({...d,text:row.text.value})
      }
      const e=scenario.value.trim(),q=advanced.value.trim();
      if(e)JSON.parse(e);if(q)JSON.parse(q);
      const instructions=JSON.stringify(req).slice(0,-1)+(e?',"scenario":'+e:'')+'}';
      delete payload.commercial;
      const data=JSON.stringify(payload).slice(0,-1)+',"commercial":'+instructions+',"questions":'+(q||JSON.stringify(questions))+'}';
      if(version!==stamp)return;
      const report=await rawReview(local?'review-files':'counsel',data);
      if(version===stamp)renderReview(out,report,'review')
    });
    const reset=reportBox(body)
  }
  mode.onchange=show;show()
}
$('counsel').onclick=()=>task(counselScreen);
$('pageCheck').onclick=()=>task(()=>exampleTool('page-check','Reconcile pages','Compare supplied native and OCR transcripts. Inspect discrepancies against the original.'));
$('transaction').onclick=()=>task(()=>exampleTool('transaction','Transaction drafts','These working clauses require local legal review and completion.'));
$('exposure').onclick=()=>task(()=>exampleTool('exposure','Model exposure','Use integer minor units and abstract days. Verify assumptions and actual contract wording.'));
$('evaluate').onclick=()=>task(()=>{
  screen('Quality checks','Run offline synthetic regressions. Independent professional assessment and matched live comparisons remain separate.');
  for(const [mode,label] of [['pilot','Run 10 cases'],['full','Run 40 cases']])button(work,label,async()=>{
    const out=reset(),r=await api('/counsel-eval',{action:'run',mode});
    add(out,'h2',r.passed+' of '+r.total+' passed');add(out,'p',r.limitation);
    for(const x of r.results)add(out,'p',x.id+' · '+x.title+' · '+(x.passed?'Pass':pretty(x.failures)));
    download(out,'Save results',pretty(r),'checks.json')
  });
  const reset=reportBox(work)
})
"""
